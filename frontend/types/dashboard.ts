export type TrendLabel = "organic" | "artificially amplified";

export interface InsightMetric {
  label: string;
  value: string;
  delta: string;
  tone?: "accent" | "teal" | "amber" | "rose";
}

