import dynamic from "next/dynamic";
import { Panel, SectionTitle } from "@/components/ui";
import { graphEdges } from "@/lib/mock-data";

const ReactFlowRenderer = dynamic(() => import("@/features/dashboard/visualization/graph-flow-canvas").then((mod) => mod.GraphFlowCanvas), {
  ssr: false,
});

export function GraphVisualizationPage() {
  return (
    <div className="grid gap-6 xl:grid-cols-[1.15fr_.85fr] animate-fade-up">
      <Panel className="overflow-hidden">
        <SectionTitle
          eyebrow="Graph Visualization"
          title="Inspect the social diffusion graph"
          description="Visualize users, tweets, and hashtags as an interactive graph to inspect possible coordination patterns."
        />
        <div className="h-[680px] rounded-[1.5rem] border border-white/6 bg-bg/40">
          <ReactFlowRenderer />
        </div>
      </Panel>

      <div className="space-y-6">
        <Panel>
          <SectionTitle eyebrow="Legend" title="Graph semantics" description="How to read nodes and edges in the graph." />
          <div className="space-y-3 text-sm">
            <LegendRow tone="bg-accent-400" title="Users" text="Accounts participating in the trend." />
            <LegendRow tone="bg-teal-400" title="Tweets" text="Content events connected to authors." />
            <LegendRow tone="bg-amber-400" title="Hashtags" text="Shared topical markers and campaign tags." />
          </div>
        </Panel>

        <Panel>
          <SectionTitle eyebrow="Graph Summary" title="Selected edges" description="Current demo graph connections." />
          <div className="space-y-3 text-sm text-muted">
            {graphEdges.map((edge) => (
              <div key={edge.id} className="rounded-2xl border border-white/6 bg-white/[0.04] p-4">
                <p className="font-medium text-white">
                  {edge.source} → {edge.target}
                </p>
                <p className="mt-1 text-muted">{edge.label}</p>
              </div>
            ))}
          </div>
        </Panel>
      </div>
    </div>
  );
}

function LegendRow({ tone, title, text }: Readonly<{ tone: string; title: string; text: string }>) {
  return (
    <div className="rounded-2xl border border-white/6 bg-white/[0.04] p-4">
      <div className="flex items-center gap-3">
        <span className={`h-2.5 w-2.5 rounded-full ${tone}`} />
        <h3 className="font-medium text-white">{title}</h3>
      </div>
      <p className="mt-2 text-sm leading-6 text-muted">{text}</p>
    </div>
  );
}
