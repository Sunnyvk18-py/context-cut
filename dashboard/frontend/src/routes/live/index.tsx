import { useEffect, useRef, useState } from "react";

const WS_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace("http", "ws") + "/ws/live";

export default function LiveView() {
  const [tokens, setTokens] = useState(0);
  const [cost, setCost] = useState(0);
  const [nodes, setNodes] = useState<{ name: string; tokens: number }[]>([]);
  const [alert, setAlert] = useState<string | null>(null);
  const [connected, setConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const backoff = useRef(1000);

  useEffect(() => {
    function connect() {
      const ws = new WebSocket(WS_URL);
      wsRef.current = ws;
      ws.onopen = () => {
        setConnected(true);
        backoff.current = 1000;
      };
      ws.onclose = () => {
        setConnected(false);
        setTimeout(connect, backoff.current);
        backoff.current = Math.min(backoff.current * 2, 30000);
      };
      ws.onmessage = (ev) => {
        const data = JSON.parse(ev.data);
        if (data.tokens_so_far) setTokens(data.tokens_so_far);
        if (data.cost_so_far) setCost(data.cost_so_far);
        if (data.node_name) {
          setNodes((prev) => [{ name: data.node_name, tokens: data.tokens_so_far || 0 }, ...prev].slice(0, 20));
        }
        if (data.latest_issue) {
          setAlert(data.latest_issue);
          setTimeout(() => setAlert(null), 5000);
        }
      };
    }
    connect();
    return () => wsRef.current?.close();
  }, []);

  return (
    <div>
      <h1>Live Token Burn</h1>
      {!connected && <p className="card">Watching for new runs...</p>}
      <div className="grid-4">
        <div className="card">
          <div className="stat-label">Tokens</div>
          <div className="stat-value mono">{tokens.toLocaleString()}</div>
        </div>
        <div className="card">
          <div className="stat-label">Cost</div>
          <div className="stat-value mono">${cost.toFixed(4)}</div>
        </div>
      </div>
      {alert && <div className="card" style={{ borderColor: "#EF4444", marginTop: "1rem" }}>{alert}</div>}
      <div className="card" style={{ marginTop: "1rem" }}>
        <h2>Node Feed</h2>
        {nodes.length === 0 ? <p>Waiting for events...</p> : nodes.map((n, i) => (
          <div key={i}>{n.name}: {n.tokens.toLocaleString()} tokens</div>
        ))}
      </div>
    </div>
  );
}
