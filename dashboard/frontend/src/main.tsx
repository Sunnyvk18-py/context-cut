import { createRoot } from "react-dom/client";
import { BrowserRouter, Route, Routes, Link } from "react-router-dom";
import Dashboard from "./routes/index";
import RunDetail from "./routes/runs/Detail";
import CompareView from "./routes/compare/index";
import LiveView from "./routes/live/index";
import "./styles.css";

function App() {
  return (
    <BrowserRouter>
      <nav className="nav">
        <Link to="/" className="logo">ContextCut</Link>
        <Link to="/">Dashboard</Link>
        <Link to="/live">Live</Link>
        <Link to="/compare">Compare</Link>
      </nav>
      <main className="main">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/runs/:id" element={<RunDetail />} />
          <Route path="/compare" element={<CompareView />} />
          <Route path="/live" element={<LiveView />} />
        </Routes>
      </main>
    </BrowserRouter>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
