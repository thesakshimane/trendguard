"use client";

import { Panel, SectionTitle, StatCard } from "@/components/ui";
import { anomalyComposition, graphMetrics, trendTimeline } from "@/lib/mock-data";
import { Cell, ComposedChart, Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis, CartesianGrid, Area } from "recharts";

export function OverviewPage() {
  return (
    <div className="space-y-6 animate-fade-up">
      <section className="grid gap-6 xl:grid-cols-[1.2fr_.8fr]">
        <Panel className="overflow-hidden">
          <SectionTitle
            eyebrow="Overview"
            title="Trend intelligence at a glance"
            description="A research-grade control room for monitoring organic spread, detecting amplification, and inspecting graph-derived evidence."
          />
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {graphMetrics.map((metric) => (
              <StatCard key={metric.label} label={metric.label} value={metric.value} delta={metric.delta} tone={metric.tone} />
            ))}
          </div>
          <div className="mt-6 h-[360px] rounded-[1.5rem] border border-white/6 bg-bg/40 p-4">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={trendTimeline}>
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
                <Legend />
                <Area type="monotone" dataKey="organic" name="Organic trends" stroke="#2dd4bf" fill="rgba(45,212,191,0.2)" />
                <Area type="monotone" dataKey="amplified" name="Amplified trends" stroke="#6366f1" fill="rgba(99,102,241,0.2)" />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </Panel>

        <div className="space-y-6">
          <Panel>
            <SectionTitle
              eyebrow="Status"
              title="System posture"
              description="Operational summary for the research pipeline and model monitoring."
            />
            <div className="space-y-4">
              <MiniStatus label="Detection model" value="GraphSAGE v1" accent="bg-accent-400" />
              <MiniStatus label="Explainability" value="GNNExplainer enabled" accent="bg-teal-400" />
              <MiniStatus label="Dataset parity" value="Stable splits" accent="bg-amber-400" />
              <MiniStatus label="Alert load" value="Moderate" accent="bg-rose-400" />
            </div>
          </Panel>

          <Panel>
            <SectionTitle
              eyebrow="Composition"
              title="Trend distribution"
              description="Share of trends classified as organic versus artificially amplified."
            />
            <div className="h-[280px]">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={anomalyComposition} dataKey="value" nameKey="name" innerRadius={72} outerRadius={108} paddingAngle={6}>
                    {anomalyComposition.map((entry) => (
                      <Cell key={entry.name} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      background: "rgba(12,18,34,0.96)",
                      border: "1px solid rgba(255,255,255,0.08)",
                      borderRadius: "16px",
                      color: "#fff",
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </Panel>
        </div>
      </section>
    </div>
  );
}

function MiniStatus({ label, value, accent }: Readonly<{ label: string; value: string; accent: string }>) {
  return (
    <div className="flex items-center justify-between rounded-2xl border border-white/6 bg-white/[0.04] px-4 py-3">
      <div className="flex items-center gap-3">
        <span className={`h-2.5 w-2.5 rounded-full ${accent}`} />
        <span className="text-sm text-muted">{label}</span>
      </div>
      <span className="text-sm font-medium text-white">{value}</span>
    </div>
  );
}
