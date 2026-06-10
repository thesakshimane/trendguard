"use client";

import { Panel, SectionTitle } from "@/components/ui";
import { datasetCoverage } from "@/lib/mock-data";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export function DatasetInsightsPage() {
  return (
    <div className="grid gap-6 xl:grid-cols-[1fr_.85fr] animate-fade-up">
      <Panel>
        <SectionTitle
          eyebrow="Dataset Insights"
          title="Inspect data coverage and class balance"
          description="Understand how the training, validation, and test splits support the model's behavior."
        />
        <div className="h-[420px] rounded-[1.5rem] border border-white/6 bg-bg/40 p-4">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={datasetCoverage}>
              <CartesianGrid stroke="rgba(148,163,184,0.12)" vertical={false} />
              <XAxis dataKey="name" stroke="#94a3b8" tickLine={false} axisLine={false} />
              <YAxis stroke="#94a3b8" tickLine={false} axisLine={false} />
              <Tooltip
                contentStyle={{
                  background: "rgba(12,18,34,0.96)",
                  border: "1px solid rgba(255,255,255,0.08)",
                  borderRadius: "16px",
                  color: "#fff",
                }}
              />
              <Bar dataKey="rows" name="Rows" fill="#6366f1" radius={[10, 10, 0, 0]} />
              <Bar dataKey="suspicious" name="Suspicious examples" fill="#f59e0b" radius={[10, 10, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </Panel>

      <div className="space-y-6">
        <Panel>
          <SectionTitle eyebrow="Quality" title="Research considerations" description="What matters when interpreting the datasets." />
          <div className="space-y-4 text-sm leading-6 text-muted">
            <p>
              The dataset mix should be described carefully because one source focuses on deep-fake-style text labels while the other focuses on bot-like account behavior.
            </p>
            <p>
              In a research report, it is better to present them as complementary signals rather than as interchangeable ground truth.
            </p>
          </div>
        </Panel>

        <Panel>
          <SectionTitle eyebrow="Checklist" title="What to inspect" description="A quick audit list for the datasets." />
          <div className="space-y-3">
            <ChecklistItem label="Missing values" text="Verify the proportion of empty cells per column." />
            <ChecklistItem label="Label mapping" text="Confirm class labels map consistently to organic/amplified outcomes." />
            <ChecklistItem label="Split integrity" text="Ensure train, validation, and test do not leak into one another." />
            <ChecklistItem label="Graph readiness" text="Check if enough entity and hashtag structure exists for graph construction." />
          </div>
        </Panel>
      </div>
    </div>
  );
}

function ChecklistItem({ label, text }: Readonly<{ label: string; text: string }>) {
  return (
    <div className="rounded-2xl border border-white/6 bg-white/[0.04] p-4">
      <p className="font-medium text-white">{label}</p>
      <p className="mt-1 text-sm leading-6 text-muted">{text}</p>
    </div>
  );
}
