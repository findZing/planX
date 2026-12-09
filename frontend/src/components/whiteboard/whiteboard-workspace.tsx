"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  Background,
  Controls,
  MarkerType,
  ReactFlow,
  type Connection,
  type Edge,
  type Node,
  useEdgesState,
  useNodesState,
} from "@xyflow/react";
import { EdgeInspector } from "@/components/whiteboard/edge-inspector";
import { NodeInspector } from "@/components/whiteboard/node-inspector";
import { NoteInspector } from "@/components/whiteboard/note-inspector";
import { ProjectOverviewInspector } from "@/components/whiteboard/project-overview-inspector";
import { StageNodeView } from "@/components/whiteboard/stage-node-view";
import { StickyNoteNodeView } from "@/components/whiteboard/sticky-note-node-view";
import {
  isNoteFlowId,
  parseNoteFlowId,
  toNoteFlowId,
} from "@/components/whiteboard/whiteboard-constants";
import { WhiteboardToolbar } from "@/components/whiteboard/whiteboard-toolbar";
import { useCanvasMutations } from "@/hooks/whiteboard/use-canvas-mutations";
import { useEdgeMutations } from "@/hooks/whiteboard/use-edge-mutations";
import { useNodeMutations } from "@/hooks/whiteboard/use-node-mutations";
import { useNoteMutations } from "@/hooks/whiteboard/use-note-mutations";
import { useUiStore } from "@/stores/ui-store";
import type { WhiteboardData } from "@/types/planx";

const nodeTypes = {
  stageNode: StageNodeView,
  stickyNote: StickyNoteNodeView,
};

interface WhiteboardWorkspaceProps {
  data: WhiteboardData;
  onOpenPlan: (nodeId: string) => void;
}

/**
 * Interactive Whiteboard (Flow) workspace with React Flow canvas, top toolbar, and contextual Right Panel.
 *
 * @param props Whiteboard data payload and callback to navigate directly to a Node's 1-1 Kanban Plan.
 */
export function WhiteboardWorkspace({ data, onOpenPlan }: WhiteboardWorkspaceProps) {
  const rightPanelOpen = useUiStore((s) => s.rightPanelOpen);
  const setRightPanelOpen = useUiStore((s) => s.setRightPanelOpen);

  const [selectedKind, setSelectedKind] = useState<"project" | "node" | "edge" | "note">(
    "project"
  );
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const resetSelection = useCallback(() => {
    setSelectedKind("project");
    setSelectedId(null);
  }, []);

  const initialFlowNodes = useMemo<Node[]>(() => {
    const stageNodes: Node[] = data.nodes.map((n) => ({
      id: n.id,
      type: "stageNode",
      position: { x: n.position_x, y: n.position_y },
      data: { node: n, onOpenPlan },
    }));
    const noteNodes: Node[] = data.notes.map((nt) => ({
      id: toNoteFlowId(nt.id),
      type: "stickyNote",
      position: { x: nt.position_x, y: nt.position_y },
      data: { note: nt },
    }));
    return [...stageNodes, ...noteNodes];
  }, [data.nodes, data.notes, onOpenPlan]);

  const initialFlowEdges = useMemo<Edge[]>(
    () =>
      data.edges.map((e) => ({
        id: e.id,
        source: e.source_node_id,
        target: e.target_node_id,
        label: e.label || undefined,
        type: "smoothstep",
        animated: e.line_style === "dashed",
        style: {
          strokeWidth: 1.75,
          stroke: "#71717a",
          strokeDasharray: e.line_style === "dashed" ? "5 4" : undefined,
        },
        markerEnd: { type: MarkerType.ArrowClosed, color: "#71717a" },
      })),
    [data.edges]
  );

  const [rfNodes, setRfNodes, onNodesChange] = useNodesState(initialFlowNodes);
  const [rfEdges, setRfEdges, onEdgesChange] = useEdgesState(initialFlowEdges);

  useEffect(() => {
    setRfNodes(initialFlowNodes);
  }, [initialFlowNodes, setRfNodes]);

  useEffect(() => {
    setRfEdges(initialFlowEdges);
  }, [initialFlowEdges, setRfEdges]);

  const { createNode, updateNode, deleteNode } = useNodeMutations({
    projectId: data.project.id,
    onCreated: (created) => {
      setErrorMsg(null);
      setSelectedKind("node");
      setSelectedId(created.id);
      setRightPanelOpen(true);
    },
    onUpdated: () => setErrorMsg(null),
    onDeleted: resetSelection,
    onError: setErrorMsg,
  });

  const { createEdge, updateEdge, deleteEdge } = useEdgeMutations({
    projectId: data.project.id,
    onDeleted: resetSelection,
    onError: setErrorMsg,
  });

  const { createNote, updateNote, deleteNote } = useNoteMutations({
    projectId: data.project.id,
    onCreated: (created) => {
      setErrorMsg(null);
      setSelectedKind("note");
      setSelectedId(created.id);
      setRightPanelOpen(true);
    },
    onDeleted: resetSelection,
    onError: setErrorMsg,
  });

  const { savePositions, autoLayout, updateProject } = useCanvasMutations({
    projectId: data.project.id,
    onProjectUpdated: () => setErrorMsg(null),
    onError: setErrorMsg,
  });

  const handleConnect = useCallback(
    (conn: Connection) => {
      if (!conn.source || !conn.target) return;
      if (isNoteFlowId(conn.source) || isNoteFlowId(conn.target)) return;
      createEdge.mutate({ source_node_id: conn.source, target_node_id: conn.target });
    },
    [createEdge]
  );

  const handleNodeDragStop = useCallback(
    (_event: React.MouseEvent | MouseEvent | TouchEvent, node: Node) => {
      if (isNoteFlowId(node.id)) {
        updateNote.mutate({
          id: parseNoteFlowId(node.id),
          payload: { position_x: node.position.x, position_y: node.position.y },
        });
      } else {
        savePositions.mutate([
          { id: node.id, position_x: node.position.x, position_y: node.position.y },
        ]);
      }
    },
    [savePositions, updateNote]
  );

  const selectedNode =
    selectedKind === "node" ? data.nodes.find((n) => n.id === selectedId) : undefined;
  const selectedEdge =
    selectedKind === "edge" ? data.edges.find((e) => e.id === selectedId) : undefined;
  const selectedNote =
    selectedKind === "note" ? data.notes.find((n) => n.id === selectedId) : undefined;

  const dismissError = useCallback(() => setErrorMsg(null), []);
  const closePanel = useCallback(() => setRightPanelOpen(false), [setRightPanelOpen]);

  return (
    <div className="flex-1 flex overflow-hidden">
      <div className="flex-1 flex flex-col overflow-hidden">
        <WhiteboardToolbar
          onAddNode={() =>
            createNode.mutate({
              title: `Stage ${data.nodes.length + 1}`,
              start_date: data.project.start_date,
              end_date: data.project.end_date,
            })
          }
          onAddNote={() =>
            createNote.mutate({
              content: "**Note**\nWrite Markdown or paste an image here.",
            })
          }
          onAutoLayout={() => autoLayout.mutate("LR")}
        />

        <div className="flex-1 relative">
          <ReactFlow
            nodes={rfNodes}
            edges={rfEdges}
            nodeTypes={nodeTypes}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onConnect={handleConnect}
            onNodeDragStop={handleNodeDragStop}
            onNodeClick={(_e, node) => {
              setErrorMsg(null);
              if (isNoteFlowId(node.id)) {
                setSelectedKind("note");
                setSelectedId(parseNoteFlowId(node.id));
              } else {
                setSelectedKind("node");
                setSelectedId(node.id);
              }
              setRightPanelOpen(true);
            }}
            onEdgeClick={(_e, edge) => {
              setErrorMsg(null);
              setSelectedKind("edge");
              setSelectedId(edge.id);
              setRightPanelOpen(true);
            }}
            onPaneClick={() => {
              setErrorMsg(null);
              resetSelection();
            }}
            fitView
          >
            <Background gap={20} size={1} />
            <Controls showInteractive={false} />
          </ReactFlow>
        </div>
      </div>

      {rightPanelOpen &&
        (selectedNode ? (
          <NodeInspector
            project={data.project}
            node={selectedNode}
            errorMsg={errorMsg}
            onDismissError={dismissError}
            onClose={closePanel}
            onOpenPlan={onOpenPlan}
            onUpdate={(payload) => updateNode.mutate({ id: selectedNode.id, payload })}
            onDelete={() => deleteNode.mutate(selectedNode.id)}
          />
        ) : selectedEdge ? (
          <EdgeInspector
            edge={selectedEdge}
            errorMsg={errorMsg}
            onDismissError={dismissError}
            onClose={closePanel}
            onUpdate={(payload) => updateEdge.mutate({ id: selectedEdge.id, payload })}
            onDelete={() => deleteEdge.mutate(selectedEdge.id)}
          />
        ) : selectedNote ? (
          <NoteInspector
            projectId={data.project.id}
            note={selectedNote}
            errorMsg={errorMsg}
            onDismissError={dismissError}
            onClose={closePanel}
            onUpdate={(payload) => updateNote.mutate({ id: selectedNote.id, payload })}
            onDelete={() => deleteNote.mutate(selectedNote.id)}
          />
        ) : (
          <ProjectOverviewInspector
            project={data.project}
            errorMsg={errorMsg}
            onDismissError={dismissError}
            onClose={closePanel}
            onUpdateProject={(payload) => updateProject.mutate(payload)}
          />
        ))}
    </div>
  );
}
