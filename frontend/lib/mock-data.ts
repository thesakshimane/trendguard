export const trendTimeline = [
  { label: "Mon", organic: 42, amplified: 18, alerts: 2 },
  { label: "Tue", organic: 55, amplified: 24, alerts: 3 },
  { label: "Wed", organic: 49, amplified: 41, alerts: 4 },
  { label: "Thu", organic: 61, amplified: 29, alerts: 3 },
  { label: "Fri", organic: 67, amplified: 52, alerts: 6 },
  { label: "Sat", organic: 73, amplified: 46, alerts: 5 },
  { label: "Sun", organic: 58, amplified: 34, alerts: 4 },
];

export const anomalyComposition = [
  { name: "Organic", value: 64, color: "#14b8a6" },
  { name: "Amplified", value: 36, color: "#6366f1" },
];

export const datasetCoverage = [
  { name: "train", rows: 20712, suspicious: 7231 },
  { name: "validation", rows: 2302, suspicious: 801 },
  { name: "test", rows: 2558, suspicious: 891 },
];

export const graphMetrics = [
  { label: "Users", value: "50.0K", delta: "+3.8%" },
  { label: "Tweets", value: "75.5K", delta: "+4.2%" },
  { label: "Hashtags", value: "969", delta: "+1.1%" },
  { label: "Amplification score", value: "0.82", delta: "High", tone: "rose" as const },
];

export const explainabilityHighlights = [
  { term: "burst_rate", score: 0.94, note: "Rapid posting cadence strongly influenced the decision." },
  { term: "follower_count", score: 0.81, note: "Low follower base with high activity suggests automation." },
  { term: "shared_hashtags", score: 0.77, note: "Repeated hashtag reuse indicates coordinated diffusion." },
];

export const graphNodes = [
  { id: "u1", type: "user", x: 40, y: 130, label: "User A", status: "seed" },
  { id: "u2", type: "user", x: 40, y: 280, label: "User B", status: "follower" },
  { id: "t1", type: "tweet", x: 310, y: 170, label: "Trend tweet", status: "viral" },
  { id: "t2", type: "tweet", x: 330, y: 300, label: "Reply burst", status: "bursty" },
  { id: "h1", type: "hashtag", x: 590, y: 130, label: "#trendguard", status: "shared" },
  { id: "h2", type: "hashtag", x: 590, y: 280, label: "#breaking", status: "shared" },
];

export const graphEdges = [
  { id: "e1", source: "u1", target: "t1", label: "posts" },
  { id: "e2", source: "u2", target: "t2", label: "posts" },
  { id: "e3", source: "t1", target: "h1", label: "contains" },
  { id: "e4", source: "t2", target: "h2", label: "contains" },
  { id: "e5", source: "u2", target: "u1", label: "follows" },
];

