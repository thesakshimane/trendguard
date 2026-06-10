"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV_ITEMS = [
  { href: "/overview", label: "Overview" },
  { href: "/trend-analysis", label: "Trend Analysis" },
  { href: "/graph-visualization", label: "Graph Visualization" },
  { href: "/model-explainability", label: "Model Explainability" },
  { href: "/dataset-insights", label: "Dataset Insights" },
] as const;

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="hidden w-80 shrink-0 border-r border-white/6 bg-[linear-gradient(180deg,rgba(12,18,34,.96),rgba(8,12,25,.92))] px-5 py-6 xl:flex xl:flex-col">
      <div className="rounded-[1.25rem] border border-white/8 bg-white/5 p-5 shadow-halo backdrop-blur-xl">
        <div className="flex items-center gap-3">
          <div className="grid h-11 w-11 place-items-center rounded-2xl bg-gradient-to-br from-accent-500 via-teal-500 to-amber-500 text-sm font-semibold text-white shadow-lg shadow-accent-500/20">
            TG
          </div>
          <div>
            <p className="text-sm font-semibold tracking-[0.25em] text-accent-200 uppercase">TrendGuard</p>
            <p className="text-xs text-muted">Research analytics platform</p>
          </div>
        </div>
        <p className="mt-4 text-sm leading-6 text-muted">
          Detect organic trends versus artificial amplification with graph intelligence, explainability, and dataset traceability.
        </p>
      </div>

      <nav className="mt-6 space-y-2">
        {NAV_ITEMS.map((item) => {
          const active = pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={[
                "group flex items-center justify-between rounded-2xl border px-4 py-3 transition-all duration-200",
                active
                  ? "border-accent-400/30 bg-accent-500/12 text-white shadow-lg shadow-accent-500/10"
                  : "border-white/6 bg-white/[0.03] text-muted hover:border-white/12 hover:bg-white/[0.05] hover:text-white",
              ].join(" ")}
            >
              <span className="text-sm font-medium">{item.label}</span>
              <span className={active ? "h-2.5 w-2.5 rounded-full bg-accent-400" : "h-2.5 w-2.5 rounded-full bg-white/20 group-hover:bg-accent-300"} />
            </Link>
          );
        })}
      </nav>

      <div className="mt-auto rounded-[1.5rem] border border-white/6 bg-gradient-to-br from-white/6 to-white/[0.02] p-5">
        <p className="text-xs uppercase tracking-[0.28em] text-muted">Pipeline status</p>
        <div className="mt-4 space-y-3 text-sm">
          <StatusRow label="Ingestion" value="Ready" tone="bg-teal-400" />
          <StatusRow label="Graph build" value="Ready" tone="bg-accent-400" />
          <StatusRow label="Model" value="GraphSAGE" tone="bg-amber-400" />
          <StatusRow label="Explainability" value="Enabled" tone="bg-rose-400" />
        </div>
      </div>
    </aside>
  );
}

function StatusRow({ label, value, tone }: Readonly<{ label: string; value: string; tone: string }>) {
  return (
    <div className="flex items-center justify-between">
      <div className="flex items-center gap-3">
        <span className={`h-2.5 w-2.5 rounded-full ${tone}`} />
        <span className="text-muted">{label}</span>
      </div>
      <span className="font-medium text-white">{value}</span>
    </div>
  );
}

