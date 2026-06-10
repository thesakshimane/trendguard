"use client";

import ReactFlow, { Background, Controls, MiniMap, type Edge, type Node } from "reactflow";
import "reactflow/dist/style.css";
import { graphEdges, graphNodes } from "@/lib/mock-data";

const nodes: Node[] = graphNodes.map((node) => ({
  id: node.id,
  position: { x: node.x, y: node.y },
  data: { label: node.label, status: node.status, nodeType: node.type },
  style: {
    borderRadius: "1rem",
    border: "1px solid rgba(255,255,255,0.08)",
    background:
      node.type === "user"
        ? "linear-gradient(135deg, rgba(99,102,241,0.16), rgba(99,102,241,0.04))"
        : node.type === "tweet"
          ? "linear-gradient(135deg, rgba(20,184,166,0.16), rgba(20,184,166,0.04))"
          : "linear-gradient(135deg, rgba(245,158,11,0.16), rgba(245,158,11,0.04))",
    color: "#eef2ff",
    boxShadow: "0 18px 48px rgba(2, 6, 23, 0.35)",
    padding: "12px 14px",
    minWidth: 140,
  },
}));

const edges: Edge[] = graphEdges.map((edge) => ({
  id: edge.id,
  source: edge.source,
  target: edge.target,
  label: edge.label,
  animated: edge.label === "posts",
  style: {
    stroke: edge.label === "posts" ? "#6366f1" : edge.label === "contains" ? "#14b8a6" : "#f59e0b",
    strokeWidth: 2,
  },
  labelStyle: { fill: "#e2e8f0", fontSize: 12, fontWeight: 500 },
}));

export function GraphFlowCanvas() {
  return (
    <div className="h-full w-full overflow-hidden rounded-[1.5rem]">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        fitView
        proOptions={{ hideAttribution: true }}
        className="bg-[radial-gradient(circle_at_center,rgba(99,102,241,0.05),transparent_36%)]"
      >
        <Background gap={24} color="rgba(148,163,184,0.12)" />
        <MiniMap
          nodeStrokeWidth={2}
          pannable
          zoomable
          maskColor="rgba(7,10,22,0.5)"
          nodeColor={(node) => {
            const type = node.data?.nodeType as string | undefined;
            if (type === "user") return "#6366f1";
            if (type === "tweet") return "#14b8a6";
            return "#f59e0b";
          }}
        />
        <Controls />
      </ReactFlow>
    </div>
  );
}

