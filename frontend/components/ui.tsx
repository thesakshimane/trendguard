import type { ReactNode } from "react";
import { cn } from "@/lib/cn";

export function Panel({ children, className }: Readonly<{ children: ReactNode; className?: string }>) {
  return (
    <section
      className={cn(
        "rounded-[1.75rem] border border-white/6 bg-[linear-gradient(180deg,rgba(17,24,39,.86),rgba(12,18,34,.92))] p-5 shadow-halo backdrop-blur-xl",
        className
      )}
    >
      {children}
    </section>
  );
}

export function SectionTitle({
  eyebrow,
  title,
  description,
}: Readonly<{ eyebrow: string; title: string; description: string }>) {
  return (
    <div className="mb-5">
      <p className="text-xs uppercase tracking-[0.32em] text-accent-200">{eyebrow}</p>
      <h2 className="mt-2 text-xl font-semibold text-white sm:text-2xl">{title}</h2>
      <p className="mt-2 max-w-3xl text-sm leading-6 text-muted">{description}</p>
    </div>
  );
}

export function StatCard({
  label,
  value,
  delta,
  tone = "accent",
}: Readonly<{ label: string; value: string; delta: string; tone?: "accent" | "teal" | "amber" | "rose" }>) {
  const toneStyles = {
    accent: "from-accent-500/18 to-accent-500/6 text-accent-200",
    teal: "from-teal-500/18 to-teal-500/6 text-teal-200",
    amber: "from-amber-500/18 to-amber-500/6 text-amber-200",
    rose: "from-rose-500/18 to-rose-500/6 text-rose-200",
  };

  return (
    <div className={cn("rounded-[1.5rem] border border-white/6 bg-gradient-to-br p-5 shadow-halo", toneStyles[tone])}>
      <p className="text-sm text-muted">{label}</p>
      <div className="mt-3 flex items-end justify-between gap-4">
        <p className="text-3xl font-semibold text-white">{value}</p>
        <span className="rounded-full border border-white/8 bg-white/[0.04] px-3 py-1 text-xs font-medium text-white">
          {delta}
        </span>
      </div>
    </div>
  );
}

