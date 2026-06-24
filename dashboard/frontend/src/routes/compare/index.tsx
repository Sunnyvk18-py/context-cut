import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { compareRuns, wasteColor, CATEGORY_COLORS } from "../../api";

type Budget = Record<keyof typeof CATEGORY_COLORS, number>;

function nodeBudget(n: Record<string, number>): Budget {
  return {
    system_prompt: n.system_prompt_tokens ?? 0,
    history: n.history_tokens ?? 0,
    tool_schemas: n.tool_schema_tokens ?? 0,
    rag: n.rag_tokens ?? 0,
    actual_task: n.actual_task_tokens ?? 0,
  };
}

function BudgetBar({ run }: { run: { nodes?: Record<string, number>[] } }) {
  const nodes = run?.nodes || [];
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
  return (
    <div className="budget-bar">
      {(Object.entries(budget) as [keyof Budget, number][]).map(([key, tokens]) => {
        const pct = total ? (100 * tokens) / total : 0;
        return tokens > 0 ? (
          <div key={key} className="budget-seg" style={{ width: `${pct}%`, background: CATEGORY_COLORS[key] }} />
        ) : null;
      })}
    </div>
  );
}

export default function CompareView() {
  const [params] = useSearchParams();
  const [beforeId, setBeforeId] = useState(params.get("before") || "");
  const [afterId, setAfterId] = useState(params.get("after") || "");
  const [data, setData] = useState<Record<string, unknown> | null>(null);

  useEffect(() => {
    if (beforeId && afterId) compareRuns(beforeId, afterId).then(setData);
  }, [beforeId, afterId]);

  const before = data?.before as Record<string, unknown> | undefined;
  const after = data?.after as Record<string, unknown> | undefined;

  return (
    <div>
      <div className="card" style={{ marginBottom: "1.5rem", display: "flex", gap: "1rem" }}>
        <input placeholder="Before run ID" value={beforeId} onChange={(e) => setBeforeId(e.target.value)} style={{ flex: 1, padding: "0.5rem", background: "#0A0E1A", border: "1px solid #1F2937", color: "#fff", borderRadius: 6 }} />
        <input placeholder="After run ID" value={afterId} onChange={(e) => setAfterId(e.target.value)} style={{ flex: 1, padding: "0.5rem", background: "#0A0E1A", border: "1px solid #1F2937", color: "#fff", borderRadius: 6 }} />
      </div>

      {data && before && after && (
        <>
          <div className="compare-grid">
            <div className="card">
              <h2>Before</h2>
              <p className="mono">{(before.total_tokens as number)?.toLocaleString()} tokens</p>
              <span className="badge" style={{ background: wasteColor(before.waste_score as number) }}>{before.waste_score as number}/100</span>
              <BudgetBar run={before as { nodes?: Record<string, number>[] }} />
            </div>
            <div className="arrow">→</div>
            <div className="card">
              <h2>After</h2>
              <p className="mono">{(after.total_tokens as number)?.toLocaleString()} tokens</p>
              <span className="badge" style={{ background: wasteColor(after.waste_score as number) }}>{after.waste_score as number}/100</span>
              <BudgetBar run={after as { nodes?: Record<string, number>[] }} />
            </div>
          </div>

          <div className="savings-panel" style={{ textAlign: "center" }}>
            You saved <span className="positive">{data.savings_pct as number}%</span> of tokens
          </div>

          <div className="card" style={{ marginTop: "1.5rem" }}>
            <h2>Per-Node Diff</h2>
            <table>
              <thead><tr><th>Node</th><th>Before</th><th>After</th><th>Diff</th></tr></thead>
              <tbody>
                {((data.node_diff as Record<string, number>[]) || []).map((row) => (
                  <tr key={String(row.node)}>
                    <td>{String(row.node)}</td>
                    <td className="mono">{row.before_tokens?.toLocaleString()}</td>
                    <td className="mono">{row.after_tokens?.toLocaleString()}</td>
                    <td className={row.diff > 0 ? "positive" : "negative"}>{row.diff?.toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
