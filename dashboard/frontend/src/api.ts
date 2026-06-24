const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

export async function fetchStats() {
  const res = await fetch(`${API}/api/stats`);
  return res.json();
}

export async function fetchRuns() {
  const res = await fetch(`${API}/api/runs`);
  return res.json();
}

export async function fetchRun(id: string) {
  const res = await fetch(`${API}/api/runs/${id}`);
  return res.json();
}

export async function compareRuns(before: string, after: string) {
  const res = await fetch(`${API}/api/compare?before=${before}&after=${after}`);
  return res.json();
}

export async function applyPatches(runId: string) {
  const res = await fetch(`${API}/api/runs/${runId}/patch`, { method: "POST" });
  return res.json();
}

export function formatTokens(n: number): string {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}K`;
  return String(n);
}

export function wasteColor(score: number): string {
  if (score < 30) return "#22C55E";
  if (score < 60) return "#EAB308";
  if (score < 80) return "#F97316";
  return "#EF4444";
}

export const CATEGORY_COLORS = {
  system_prompt: "#EF4444",
  history: "#F97316",
  tool_schemas: "#EAB308",
  rag: "#A855F7",
  actual_task: "#22C55E",
};
