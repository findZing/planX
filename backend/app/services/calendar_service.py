"""Domain service for Calendar scheduling, daily recurrence expansion, and day summaries."""

from __future__ import annotations

import uuid
from datetime import date
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_context import AuthContext
from app.core.exceptions import NotFoundError
from app.repositories.comment_repo import CommentRepository
from app.repositories.plan_repo import PlanRepository
from app.repositories.project_repo import ProjectRepository
from app.repositories.whiteboard_repo import WhiteboardRepository
from app.schemas.calendar import (
    CalendarDayCommentSummary,
    CalendarOccurrence,
    CalendarRead,
)
from app.schemas.plan import WorkItemRead
from app.services.authorization_service import AuthorizationService
from app.services.recurrence import (
    build_daily_log_lookup,
    compute_daily_occurrence_dates,
)
from app.services.serializers import to_node_read, to_project_read, to_work_item_read
from app.services.timeline import validate_date_order


class CalendarService:
    """Business logic for building Project Calendar views over a date window."""

    def __init__(
        self,
        session: AsyncSession,
        actor: Optional[AuthContext] = None,
    ) -> None:
        """Initialize CalendarService with an async database session and actor context.

        Args:
            session: Active AsyncSession for database transactions.
            actor: Authenticated AuthContext enforcing project RBAC.
        """
        self.session = session
        self.actor = actor
        self.authz = AuthorizationService(session, actor)
        self.project_repo = ProjectRepository(session)
        self.whiteboard_repo = WhiteboardRepository(session)
        self.plan_repo = PlanRepository(session)
        self.comment_repo = CommentRepository(session)

    async def get_calendar(
        self,
        project_id: uuid.UUID,
        start_date: date,
        end_date: date,
    ) -> CalendarRead:
        """Return scheduled tasks, expanded Daily Recurring instances, unscheduled tasks, and day comments.

        Args:
            project_id: Target Project UUID.
            start_date: Inclusive calendar range start date.
            end_date: Inclusive calendar range end date.

        Returns:
            CalendarRead payload for Month Grid and Day Detail views.

        Raises:
            NotFoundError: If the project does not exist.
            TimelineViolationError: If start_date > end_date.
        """
        actor = self.authz.require_actor()
        validate_date_order(start_date, end_date, "Calendar query")
        project = await self.project_repo.get_project(project_id, with_children=True)
        if project is None:
            raise NotFoundError("Project", project_id)
        await self.authz.require_read(project_id)

        nodes = await self.whiteboard_repo.get_whiteboard_nodes(project_id)
        nodes_by_id = {n.id: n for n in nodes}
        all_items = await self.plan_repo.get_project_work_items(project_id)
        node_comment_counts = await self.comment_repo.count_comments_by_target(
            project_id, "whiteboard_node"
        )
        item_comment_counts = await self.comment_repo.count_comments_by_target(
            project_id, "work_item"
        )
        day_comments = await self.comment_repo.count_calendar_day_comments(
            project_id, start_date, end_date
        )

        scheduled: List[WorkItemRead] = []
        unscheduled: List[WorkItemRead] = []
        recurring_reads: List[WorkItemRead] = []
        daily_occurrences: List[CalendarOccurrence] = []

        for item in all_items:
            item_read = to_work_item_read(item, item_comment_counts.get(item.id, 0))
            if item.is_recurring_daily:
                recurring_reads.append(item_read)
                occ_dates = compute_daily_occurrence_dates(
                    project=project,
                    node=nodes_by_id.get(item.node_id),
                    item=item,
                    range_start=start_date,
                    range_end=end_date,
                )
                log_map = build_daily_log_lookup(item)
                for occ_date in occ_dates:
                    daily_occurrences.append(
                        CalendarOccurrence(
                            work_item=item_read,
                            occurrence_date=occ_date,
                            is_daily_instance=True,
                            is_completed_for_date=log_map.get(occ_date, False),
                        )
                    )
                continue

            item_start = item.start_date or item.due_date
            item_end = item.due_date or item.start_date
            if item_start is None or item_end is None:
                unscheduled.append(item_read)
            elif item_start <= end_date and item_end >= start_date:
                scheduled.append(item_read)

        return CalendarRead(
            project=to_project_read(project, current_user_id=actor.user_id),
            nodes=[to_node_read(n, node_comment_counts.get(n.id, 0)) for n in nodes],
            scheduled_items=scheduled,
            daily_occurrences=daily_occurrences,
            unscheduled_items=unscheduled,
            recurring_items=recurring_reads,
            day_comment_counts=[
                CalendarDayCommentSummary(target_date=d, count=c) for d, c in day_comments
            ],
        )
