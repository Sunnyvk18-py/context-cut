import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, ReferenceLine } from "recharts";
import { fetchStats, fetchRuns, formatTokens, wasteColor } from "../api";

export default function Dashboard() {
  const [stats, setStats] = useState<any>(null);
  const [runs, setRuns] = useState<any[]>([]);

  useEffect(() => {
    fetchStats().then(setStats);
    fetchRuns().then((d) => setRuns(d.items || []));
  }, []);

  if (!stats) return <p>Loading...</p>;

  const topWasters = [...runs].sort((a, b) => b.waste_score - a.waste_score).slice(0, 5);
  const totalSavingsTokens = runs.reduce((s, r) => s + (r.estimated_savings_tokens || 0), 0);
  const totalSavingsUsd = runs.reduce((s, r) => s + (r.estimated_savings_usd || 0), 0);

  return (
    <div>
      <div className="grid-4">
        <div className="card"><div className="stat-label">Total Runs Analyzed</div><div className="stat-value">{stats.total_runs}</div></div>
        <div className="card"><div className="stat-label">Total Tokens Analyzed</div><div className="stat-value">{formatTokens(stats.total_tokens_analyzed)}</div></div>
        <div className="card"><div className="stat-label">Total Cost Analyzed</div><div className="stat-value">${stats.total_cost_analyzed_usd?.toFixed(2)}</div></div>
        <div className="card"><div className="stat-label">Avg Waste Score</div><div className="stat-value" style={{ color: wasteColor(stats.avg_waste_score) }}>{stats.avg_waste_score}</div></div>
      </div>

      <div className="grid-2">
        <div className="card">
          <h2>Waste Trend (30 days)</h2>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={stats.waste_trend}>
              <XAxis dataKey="date" stroke="#9CA3AF" fontSize={11} />
              <YAxis stroke="#9CA3AF" fontSize={11} domain={[0, 100]} />
              <Tooltip contentStyle={{ background: "#111827", border: "1px solid #1F2937" }} />
              <ReferenceLine y={30} stroke="#22C55E" strokeDasharray="4 4" />
              <Line type="monotone" dataKey="avg_waste_score" stroke="#EF4444" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
        <div className="card">
          <h2>Top Wasters</h2>
          <table>
            <thead><tr><th>Agent</th><th>Model</th><th>Waste</th><th>Savings</th></tr></thead>
            <tbody>
              {topWasters.map((r) => (
                <tr key={r.run_id}>
                  <td><Link to={`/runs/${r.run_id}`}>{r.agent_name}</Link></td>
                  <td>{r.model}</td>
                  <td style={{ color: wasteColor(r.waste_score) }}>{r.waste_score}</td>
                  <td className="mono">{formatTokens(r.estimated_savings_tokens)}</td>
                </tr>
              ))}
              {!topWasters.length && <tr><td colSpan={4}>No runs yet</td></tr>}
            </tbody>
          </table>
        </div>
      </div>

      <div className="savings-panel">
        By applying all available patches across {runs.length} runs, you could save{" "}
        <span className="mono">{formatTokens(totalSavingsTokens)}</span> tokens (~$
        {totalSavingsUsd.toFixed(2)}) per day based on your current run frequency.
      </div>
    </div>
  );
}
