import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Legend } from "recharts";
import { applyPatches, fetchRun, wasteColor, CATEGORY_COLORS } from "../../api";

type Budget = {
  system_prompt: number;
  history: number;
  tool_schemas: number;
  rag: number;
  actual_task: number;
};

function nodeBudget(n: Record<string, number>): Budget {
  return {
    system_prompt: n.system_prompt_tokens ?? 0,
    history: n.history_tokens ?? 0,
    tool_schemas: n.tool_schema_tokens ?? 0,
    rag: n.rag_tokens ?? 0,
    actual_task: n.actual_task_tokens ?? 0,
  };
}

export default function RunDetail() {
  const { id } = useParams();
  const [run, setRun] = useState<Record<string, unknown> | null>(null);
  const [patchResult, setPatchResult] = useState<Record<string, unknown> | null>(null);

  useEffect(() => {
    if (id) fetchRun(id).then(setRun);
  }, [id]);

  if (!run) return <p>Loading...</p>;

  const nodes = (run.nodes as Record<string, number>[]) || [];
  const budget = nodes.reduce<Budget>(
    (acc, n) => {
      const b = nodeBudget(n);
      acc.system_prompt += b.system_prompt;
      acc.history += b.history;
      acc.tool_schemas += b.tool_schemas;
      acc.rag += b.rag;
      acc.actual_task += b.actual_task;
      return acc;
    },
    { system_prompt: 0, history: 0, tool_schemas: 0, rag: 0, actual_task: 0 }
  );
  const total =
    budget.system_prompt + budget.history + budget.tool_schemas + budget.rag + budget.actual_task;

  const segments = [
    ["system_prompt", "System Prompt"],
    ["history", "Message History"],
    ["tool_schemas", "Tool Schemas"],
    ["rag", "RAG Context"],
    ["actual_task", "Actual Task"],
  ] as const;

  const chartData = nodes.map((n) => {
    const b = nodeBudget(n);
    return {
      name: String(n.node_name ?? "node"),
      system_prompt: b.system_prompt,
      history: b.history,
      tool_schemas: b.tool_schemas,
      rag: b.rag,
      actual_task: b.actual_task,
    };
  });

  const issues = (run.issues as Record<string, unknown>[]) || [];
  const autoPatchable = issues.filter((i) => i.auto_patchable);

  async function handlePatch() {
    const result = await applyPatches(run!.run_id as string);
    setPatchResult(result);
  }

  return (
    <div>
      <div className="grid-4" style={{ gridTemplateColumns: "repeat(5, 1fr)" }}>
        <div className="card"><div className="stat-label">Agent</div><div>{String(run.agent_name)}</div></div>
        <div className="card"><div className="stat-label">Model</div><div>{String(run.model)}</div></div>
        <div className="card"><div className="stat-label">Date</div><div>{new Date(String(run.created_at)).toLocaleDateString()}</div></div>
        <div className="card"><div className="stat-label">Tokens</div><div className="mono">{(run.total_tokens as number)?.toLocaleString()}</div></div>
        <div className="card"><div className="stat-label">Waste Score</div><div className="badge" style={{ background: wasteColor(run.waste_score as number), color: "#fff" }}>{run.waste_score as number}/100</div></div>
      </div>

      <div className="card" style={{ marginBottom: "1.5rem" }}>
        <h2>Context Budget Breakdown</h2>
        <div className="budget-bar">
          {segments.map(([key]) => {
            const tokens = budget[key];
            const pct = total ? (100 * tokens) / total : 0;
            return tokens > 0 ? (
              <div key={key} className="budget-seg" style={{ width: `${pct}%`, background: CATEGORY_COLORS[key] }} title={`${key}: ${tokens}`} />
            ) : null;
          })}
        </div>
        {segments.map(([key, label]) => {
          const tokens = budget[key];
          const pct = total ? ((100 * tokens) / total).toFixed(1) : "0";
          return <div key={key}>{label}: <span className="mono">{tokens.toLocaleString()}</span> tokens ({pct}%)</div>;
        })}
        <p style={{ marginTop: "0.5rem", color: "#22C55E" }}>
          Only {total ? ((100 * budget.actual_task) / total).toFixed(1) : 0}% of your tokens did actual work
        </p>
      </div>

      <div className="card" style={{ marginBottom: "1.5rem" }}>
        <h2>Node Budget</h2>
        <ResponsiveContainer width="100%" height={280}>
          <BarChart data={chartData}>
            <XAxis dataKey="name" stroke="#9CA3AF" fontSize={11} />
            <YAxis stroke="#9CA3AF" fontSize={11} />
            <Tooltip contentStyle={{ background: "#111827", border: "1px solid #1F2937" }} />
            <Legend />
            <Bar dataKey="system_prompt" stackId="a" fill={CATEGORY_COLORS.system_prompt} />
            <Bar dataKey="history" stackId="a" fill={CATEGORY_COLORS.history} />
            <Bar dataKey="tool_schemas" stackId="a" fill={CATEGORY_COLORS.tool_schemas} />
            <Bar dataKey="rag" stackId="a" fill={CATEGORY_COLORS.rag} />
            <Bar dataKey="actual_task" stackId="a" fill={CATEGORY_COLORS.actual_task} />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="card" style={{ marginBottom: "1.5rem" }}>
        <h2>Issues ({issues.length})</h2>
        {issues.map((issue, i) => (
          <div className="issue-card" key={i}>
            <span className="badge" style={{ background: wasteColor(issue.severity === "critical" ? 90 : 50) }}>{String(issue.severity).toUpperCase()}</span>{" "}
            {String(issue.issue_type)}
            <p>{String(issue.description)}</p>
            <div className="fix-box">{String(issue.fix_suggestion)}</div>
            {issue.auto_patchable ? <span style={{ color: "#22C55E" }}>Auto-fix available</span> : null}
          </div>
        ))}
      </div>

      {autoPatchable.length > 0 && (
        <button className="btn" onClick={handlePatch}>Apply {autoPatchable.length} Auto-Patches</button>
      )}
      {patchResult && (
        <div className="card" style={{ marginTop: "1rem" }}>
          Saved {(patchResult.tokens_saved as number)?.toLocaleString()} tokens.{" "}
          <Link to={`/compare?before=${run.run_id}&after=${patchResult.patched_run_id}`}>View comparison</Link>
        </div>
      )}
    </div>
  );
}
