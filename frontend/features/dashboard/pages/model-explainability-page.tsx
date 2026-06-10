import { Panel, SectionTitle } from "@/components/ui";
import { explainabilityHighlights } from "@/lib/mock-data";

export function ModelExplainabilityPage() {
  return (
    <div className="grid gap-6 xl:grid-cols-[1fr_.9fr] animate-fade-up">
      <Panel>
        <SectionTitle
          eyebrow="Model Explainability"
          title="Why the model made this prediction"
          description="Human-readable evidence ranked by influence, ready for technical review or academic presentation."
        />
        <div className="space-y-4">
          {explainabilityHighlights.map((item, index) => (
            <div key={item.term} className="rounded-[1.5rem] border border-white/6 bg-white/[0.04] p-4">
              <div className="flex items-center justify-between gap-4">
                <div>
                  <p className="text-xs uppercase tracking-[0.28em] text-muted">Signal {index + 1}</p>
                  <h3 className="mt-1 text-lg font-semibold text-white">{item.term}</h3>
                </div>
                <div className="rounded-full border border-white/8 bg-white/[0.04] px-3 py-1 text-sm font-medium text-white">
                  {Math.round(item.score * 100)}%
                </div>
              </div>
              <p className="mt-3 text-sm leading-6 text-muted">{item.note}</p>
            </div>
          ))}
        </div>
      </Panel>

      <div className="space-y-6">
        <Panel>
          <SectionTitle eyebrow="Presentation" title="How to explain it" description="A clean sequence for an academic talk." />
          <ol className="space-y-3 text-sm leading-6 text-muted">
            <ExplainStep index="1" title="Prediction" text="Start with the final class label and confidence." />
            <ExplainStep index="2" title="Local evidence" text="Show the top nodes and edges identified by GNNExplainer." />
            <ExplainStep index="3" title="Feature drivers" text="Explain the feature pattern that tipped the decision." />
            <ExplainStep index="4" title="Caveat" text="State that the explanation is local and does not generalize to all trends." />
          </ol>
        </Panel>

        <Panel>
          <SectionTitle eyebrow="Artifacts" title="Deliverables" description="Outputs that can be shared with reviewers." />
          <div className="space-y-3 text-sm text-muted">
            <Artifact label="Markdown report" text="Narrative summary with ranked evidence." />
            <Artifact label="Mermaid diagram" text="A compact diagram suitable for reports and slides." />
            <Artifact label="JSON payload" text="Structured data for backend storage and APIs." />
          </div>
        </Panel>
      </div>
    </div>
  );
}

function ExplainStep({ index, title, text }: Readonly<{ index: string; title: string; text: string }>) {
  return (
    <li className="rounded-2xl border border-white/6 bg-white/[0.04] p-4">
      <div className="flex items-center gap-3">
        <div className="grid h-8 w-8 place-items-center rounded-xl bg-accent-500/20 text-sm font-semibold text-accent-200">{index}</div>
        <h3 className="font-medium text-white">{title}</h3>
      </div>
      <p className="mt-2 text-sm leading-6 text-muted">{text}</p>
    </li>
  );
}

function Artifact({ label, text }: Readonly<{ label: string; text: string }>) {
  return (
    <div className="rounded-2xl border border-white/6 bg-white/[0.04] p-4">
      <p className="font-medium text-white">{label}</p>
      <p className="mt-1 leading-6">{text}</p>
    </div>
  );
}

