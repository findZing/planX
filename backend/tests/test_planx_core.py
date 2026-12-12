"""Async unit and integration tests for planX core domain rules."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.auth_context import AuthContext
from app.core.config import get_settings
from app.core.exceptions import ConflictError, TimelineViolationError, ValidationError
from app.db.session import Base
from app.models.entities import Comment, CommentMention, Notification, ProjectMember, User, WorkItem
from app.schemas.dto import (
    CommentCreate,
    DailyLogToggleRequest,
    KanbanColumnCreate,
    ProjectCreate,
    ProjectUpdate,
    WhiteboardEdgeCreate,
    WhiteboardNodeCreate,
    WhiteboardNodeUpdate,
    WorkItemCreate,
    WorkItemMove,
    WorkItemUpdate,
)
from app.services.planx_service import PlanXService


@pytest_asyncio.fixture
async def db_session(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> AsyncGenerator[AsyncSession, None]:
    """Provide an isolated in-memory SQLite async database session for each test."""
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setenv("MAX_UPLOAD_SIZE_MB", "10")
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:3000")
    monkeypatch.setenv("MCP_ALLOWED_HOSTS", "localhost:*,127.0.0.1:*")
    monkeypatch.setenv("LOG_LEVEL", "INFO")
    monkeypatch.setenv("AUTH_SECRET_KEY", "test-secret-key-at-least-32-chars-long-001")
    monkeypatch.setenv("FRONTEND_URL", "http://localhost:3000")
    get_settings.cache_clear()

    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    await engine.dispose()
    get_settings.cache_clear()


async def _make_test_service(db_session: AsyncSession) -> PlanXService:
    """Create a test owner User and return a user-scoped PlanXService."""
    user = User(
        username="test_owner",
        display_name="Test Owner",
        email="owner@example.com",
        actor_type="human",
        is_active=True,
    )
    db_session.add(user)
    await db_session.flush()
    actor = AuthContext(
        user_id=user.id,
        username=user.username,
        display_name=user.display_name,
        actor_type="human",
        source="web",
    )
    return PlanXService(db_session, actor=actor)


@pytest.mark.asyncio
async def test_strict_hierarchical_timeline_and_shrink_protection(db_session: AsyncSession) -> None:
    """Verify Project -> Node -> WorkItem strict date bounds and shrink protection."""
    service = await _make_test_service(db_session)

    project = await service.create_project(
        ProjectCreate(
            name="planX MVP",
            start_date=date(2026, 12, 1),
            end_date=date(2026, 12, 31),
        )
    )

    # Node outside Project window must fail
    with pytest.raises(TimelineViolationError):
        await service.create_node(
            project.id,
            WhiteboardNodeCreate(
                title="Invalid Node",
                start_date=date(2026, 11, 25),
                end_date=date(2026, 12, 5),
            ),
        )

    node = await service.create_node(
        project.id,
        WhiteboardNodeCreate(
            title="Backend API",
            start_date=date(2026, 12, 6),
            end_date=date(2026, 12, 14),
        ),
    )

    # WorkItem outside Node window must fail
    with pytest.raises(TimelineViolationError):
        await service.create_work_item(
            node.id,
            WorkItemCreate(title="Out of bounds task", due_date=date(2026, 12, 20)),
        )

    item = await service.create_work_item(
        node.id,
        WorkItemCreate(
            title="Valid task",
            start_date=date(2026, 12, 8),
            due_date=date(2026, 12, 11),
        ),
    )
    assert item.due_date == date(2026, 12, 11)

    # Shrinking Node end_date before child WorkItem due_date must fail
    with pytest.raises(TimelineViolationError):
        await service.update_node(node.id, WhiteboardNodeUpdate(end_date=date(2026, 12, 10)))

    # Shrinking Project end_date before child Node end_date must fail
    with pytest.raises(TimelineViolationError):
        await service.update_project(project.id, ProjectUpdate(end_date=date(2026, 12, 12)))


@pytest.mark.asyncio
async def test_kanban_column_locks_migration_and_node_status_sync(db_session: AsyncSession) -> None:
    """Verify Backlog/Done locks, task migration on custom column delete, and Node status sync."""
    service = await _make_test_service(db_session)
    project = await service.create_project(ProjectCreate(name="Kanban Test"))
    node = await service.create_node(project.id, WhiteboardNodeCreate(title="Phase 1"))

    plan = await service.get_node_plan(node.id)
    assert [c.name for c in plan.columns] == ["Backlog", "To Do", "In Progress", "Review", "Done"]
    backlog_col = plan.columns[0]
    in_progress_col = plan.columns[2]
    done_col = plan.columns[4]

    # Locked Backlog and Done cannot be deleted
    with pytest.raises(ConflictError):
        await service.delete_column(backlog_col.id)
    with pytest.raises(ConflictError):
        await service.delete_column(done_col.id)

    # Add custom QA column between Backlog and Done
    qa_col = await service.create_column(node.id, KanbanColumnCreate(name="QA"))

    # Create task in Backlog -> node stays not_started
    task = await service.create_work_item(node.id, WorkItemCreate(title="Build API"))
    wb = await service.get_whiteboard(project.id)
    assert wb.nodes[0].status == "not_started"

    # Move task into QA -> node transitions to in_progress
    await service.move_work_item(task.id, WorkItemMove(target_column_id=qa_col.id, position=0))
    wb = await service.get_whiteboard(project.id)
    assert wb.nodes[0].status == "in_progress"

    # Deleting non-empty QA column without target_column_id fails
    with pytest.raises(ValidationError):
        await service.delete_column(qa_col.id)

    # Deleting QA column with target_column_id migrates task safely
    await service.delete_column(qa_col.id, target_column_id=in_progress_col.id)
    updated_plan = await service.get_node_plan(node.id)
    in_prog = next(c for c in updated_plan.columns if c.id == in_progress_col.id)
    assert len(in_prog.work_items) == 1

    # Complete Node Plan -> syncs completed; Reopen -> reverts to in_progress
    comp = await service.set_node_plan_completion(node.id, is_completed=True, force=True)
    assert comp.node.status == "completed"
    assert comp.incomplete_task_count == 1

    reopened = await service.set_node_plan_completion(node.id, is_completed=False)
    assert reopened.node.status == "in_progress"


@pytest.mark.asyncio
async def test_daily_recurring_task_stop_rules_and_logs(db_session: AsyncSession) -> None:
    """Verify daily task recurrence, per-day completion logs, Pause stop rule, and Project Completed stop rule."""
    service = await _make_test_service(db_session)
    today = date.today()
    day1 = today - timedelta(days=2)
    day2 = today - timedelta(days=1)
    future_end = today + timedelta(days=7)

    project = await service.create_project(
        ProjectCreate(
            name="Daily Habit Project",
            start_date=day1,
            end_date=today + timedelta(days=20),
        )
    )
    node = await service.create_node(
        project.id,
        WhiteboardNodeCreate(
            title="Daily Ops",
            start_date=day1,
            end_date=future_end,
        ),
    )
    daily_task = await service.create_work_item(
        node.id,
        WorkItemCreate(
            title="Daily Standup",
            start_date=day1,
            is_recurring_daily=True,
        ),
    )

    # Log day1 and day2 completed
    await service.toggle_daily_log(
        daily_task.id, DailyLogToggleRequest(log_date=day1, is_completed=True)
    )
    await service.toggle_daily_log(
        daily_task.id, DailyLogToggleRequest(log_date=day2, is_completed=True)
    )

    cal_active = await service.get_calendar(project.id, day1, future_end)
    assert len(cal_active.daily_occurrences) == 10
    d1_occ = next(o for o in cal_active.daily_occurrences if o.occurrence_date == day1)
    today_occ = next(o for o in cal_active.daily_occurrences if o.occurrence_date == today)
    assert d1_occ.is_completed_for_date is True
    assert today_occ.is_completed_for_date is False

    # Pause task -> no future occurrences after today, historical logs preserved
    await service.update_work_item(daily_task.id, WorkItemUpdate(recurrence_status="paused"))
    cal_paused = await service.get_calendar(project.id, day1, future_end)
    occ_dates_paused = [o.occurrence_date for o in cal_paused.daily_occurrences]
    assert day1 in occ_dates_paused
    assert day2 in occ_dates_paused
    assert future_end not in occ_dates_paused

    # Resume task then mark Project completed -> stops future occurrences too
    await service.update_work_item(daily_task.id, WorkItemUpdate(recurrence_status="active"))
    await service.update_project(project.id, ProjectUpdate(status="completed"))
    cal_done = await service.get_calendar(project.id, day1, future_end)
    occ_dates_done = [o.occurrence_date for o in cal_done.daily_occurrences]
    assert future_end not in occ_dates_done


@pytest.mark.asyncio
async def test_comments_media_upload_and_dag_auto_layout(db_session: AsyncSession) -> None:
    """Verify comments across Node/WorkItem/CalendarDay, image upload, and DAG auto-layout."""
    service = await _make_test_service(db_session)
    project = await service.create_project(ProjectCreate(name="Collab & Media"))
    n1 = await service.create_node(project.id, WhiteboardNodeCreate(title="Start"))
    n2 = await service.create_node(project.id, WhiteboardNodeCreate(title="Finish"))
    await service.create_edge(
        project.id,
        WhiteboardEdgeCreate(source_node_id=n1.id, target_node_id=n2.id, label="Next"),
    )

    laid_out = await service.auto_layout_whiteboard(project.id, direction="LR")
    by_id = {n.id: n for n in laid_out}
    assert by_id[n2.id].position_x > by_id[n1.id].position_x

    # Upload PNG image
    asset = await service.save_image_upload(
        project.id, "wireframe.png", "image/png", b"\x89PNG\r\n\x1a\nfakebytes"
    )
    assert asset.markdown.startswith("![wireframe.png](/api/v1/uploads/")

    # Invalid file type rejected
    with pytest.raises(ValidationError):
        await service.save_image_upload(project.id, "bad.exe", "application/x-msdownload", b"abc")

    # Comments on WhiteboardNode, WorkItem, and CalendarDay
    task = await service.create_work_item(n1.id, WorkItemCreate(title="Task 1"))
    await service.create_comment(
        project.id,
        CommentCreate(target_type="whiteboard_node", target_id=n1.id, content=f"Look: {asset.markdown}"),
    )
    await service.create_comment(
        project.id,
        CommentCreate(target_type="work_item", target_id=task.id, content="Done via MCP", author_type="ai_agent"),
    )
    await service.create_comment(
        project.id,
        CommentCreate(target_type="calendar_day", target_date=date(2026, 12, 10), content="Daily note"),
    )

    node_comments = await service.list_comments(project.id, "whiteboard_node", target_id=n1.id)
    task_comments = await service.list_comments(project.id, "work_item", target_id=task.id)
    day_comments = await service.list_comments(project.id, "calendar_day", target_date=date(2026, 12, 10))
    assert len(node_comments) == 1
    assert len(task_comments) == 1 and task_comments[0].author_type == "ai_agent"
    assert len(day_comments) == 1


@pytest.mark.asyncio
async def test_phase2_user_agent_database_foundation(db_session: AsyncSession) -> None:
    """Verify User (human & ai_agent), ProjectMember, CommentMention, Notification, and assignee FK."""
    service = await _make_test_service(db_session)
    project = await service.create_project(ProjectCreate(name="Phase 2 Prep"))
    node = await service.create_node(project.id, WhiteboardNodeCreate(title="Collab Stage"))
    task = await service.create_work_item(node.id, WorkItemCreate(title="Assigned Task"))

    human = User(username="manh", display_name="Nguyễn Hữu Mạnh", email="manh@example.com", actor_type="human")
    agent = User(username="antigravity", display_name="Antigravity Agent", actor_type="ai_agent")
    db_session.add_all([human, agent])
    await db_session.flush()

    db_session.add_all(
        [
            ProjectMember(project_id=project.id, user_id=human.id, role="owner"),
            ProjectMember(project_id=project.id, user_id=agent.id, role="agent"),
        ]
    )

    orm_task = await db_session.get(WorkItem, task.id)
    assert orm_task is not None
    orm_task.assignee_id = agent.id
    orm_task.created_by_id = human.id

    comment = Comment(
        project_id=project.id,
        target_type="work_item",
        target_id=task.id,
        author_type="user",
        author_id=human.id,
        content="Hey @antigravity please review this task",
    )
    db_session.add(comment)
    await db_session.flush()

    mention = CommentMention(comment_id=comment.id, mentioned_user_id=agent.id)
    notif = Notification(
        recipient_id=agent.id,
        actor_id=human.id,
        project_id=project.id,
        type="comment_mention",
        target_type="comment",
        target_id=comment.id,
        payload={"task_title": task.title},
    )
    db_session.add_all([mention, notif])
    await db_session.commit()

    saved_task = await db_session.get(WorkItem, task.id)
    saved_notif = await db_session.get(Notification, notif.id)
    assert saved_task is not None and saved_task.assignee_id == agent.id
    assert saved_notif is not None and saved_notif.recipient_id == agent.id and saved_notif.is_read is False
