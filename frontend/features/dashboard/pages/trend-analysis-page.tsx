"use client";

import { Panel, SectionTitle } from "@/components/ui";
import { trendTimeline } from "@/lib/mock-data";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export function TrendAnalysisPage() {
  return (
    <div className="grid gap-6 xl:grid-cols-[1.1fr_.9fr] animate-fade-up">
      <Panel>
        <SectionTitle
          eyebrow="Trend Analysis"
          title="Inspect trend velocity and anomaly pressure"
          description="Compare organic growth against amplified activity with weekly time-series and alert intensity."
        />
        <div className="h-[420px] rounded-[1.5rem] border border-white/6 bg-bg/40 p-4">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={trendTimeline}>
              <CartesianGrid stroke="rgba(148,163,184,0.12)" vertical={false} />
              <XAxis dataKey="label" stroke="#94a3b8" tickLine={false} axisLine={false} />
              <YAxis stroke="#94a3b8" tickLine={false} axisLine={false} />
              <Tooltip
                contentStyle={{
                  background: "rgba(12,18,34,0.96)",
                  border: "1px solid rgba(255,255,255,0.08)",
                  borderRadius: "16px",
                  color: "#fff",
                }}
              />
              <Bar dataKey="organic" name="Organic" fill="#2dd4bf" radius={[10, 10, 0, 0]} />
              <Bar dataKey="amplified" name="Amplified" fill="#6366f1" radius={[10, 10, 0, 0]} />
              <Bar dataKey="alerts" name="Alerts" fill="#f59e0b" radius={[10, 10, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </Panel>

      <div className="space-y-6">
        <Panel>
          <SectionTitle eyebrow="Signal Notes" title="Analyst observations" description="Interpretation cues that matter during review." />
          <ul className="space-y-4">
            <Note tone="bg-accent-400" title="Burst detection" text="Sharp clusters of posts over short time windows are consistent with coordination." />
            <Note tone="bg-teal-400" title="Content similarity" text="Reused phrasing and repeated links strengthen the amplification hypothesis." />
            <Note tone="bg-amber-400" title="Follower imbalance" text="High posting activity with low follower base often increases suspicion." />
          </ul>
        </Panel>

        <Panel>
          <SectionTitle eyebrow="Research Frame" title="Decision context" description="How to read the trend score in an academic setting." />
          <div className="space-y-3 text-sm leading-6 text-muted">
            <p>
              The dashboard emphasizes multi-source evidence rather than a single model score. This helps distinguish genuine virality from scripted amplification.
            </p>
            <p>
              In a presentation, the safest interpretation is to show the time-series first, then the graph evidence, then the explainability report.
            </p>
          </div>
        </Panel>
      </div>
    </div>
  );
}

function Note({ tone, title, text }: Readonly<{ tone: string; title: string; text: string }>) {
  return (
    <li className="rounded-2xl border border-white/6 bg-white/[0.04] p-4">
      <div className="flex items-center gap-3">
        <span className={`h-2.5 w-2.5 rounded-full ${tone}`} />
        <h3 className="font-medium text-white">{title}</h3>
      </div>
      <p className="mt-2 text-sm leading-6 text-muted">{text}</p>
    </li>
  );
}
