import { useEffect, useState } from "react";
import type { ValidationReport } from "./types";
import { Overview } from "./views/Overview";
import { Investigation } from "./views/Investigation";
import { NetworkGraph } from "./views/NetworkGraph";
import { Decision } from "./views/Decision";
import { Memory } from "./views/Memory";
import { Benchmarks } from "./views/Benchmarks";

const TABS = [
  { id: "overview", label: "Network Console" },
  { id: "investigation", label: "Investigation" },
  { id: "graph", label: "Network Graph" },
  { id: "decision", label: "Prediction & Decision" },
  { id: "memory", label: "Memory" },
  { id: "benchmarks", label: "Benchmarks" },
] as const;

type TabId = (typeof TABS)[number]["id"];

export function App() {
  const [report, setReport] = useState<ValidationReport | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [tab, setTab] = useState<TabId>("overview");

  useEffect(() => {
    fetch("./data/validation_report.json")
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`HTTP ${r.status}`))))
      .then(setReport)
      .catch((e) => setErr(String(e)));
  }, []);

  return (
    <div className="app">
      <aside className="side">
        <div className="brand">
          <div className="brand-mark">◈</div>
          <div>
            <div className="brand-t">AEGIS Nexus</div>
            <div className="brand-s">Payment Network Intelligence</div>
          </div>
        </div>
        <nav>
          {TABS.map((t) => (
            <button key={t.id} className={tab === t.id ? "nav on" : "nav"} onClick={() => setTab(t.id)}>
              {t.label}
            </button>
          ))}
        </nav>
        <div className="side-foot">
          Console renders <b>real exported engine outputs</b> (M7). No live data.
        </div>
      </aside>

      <main className="main">
        {err && (
          <div className="banner">
            Could not load <code>data/validation_report.json</code> ({err}). Generate it with{" "}
            <code>python -m aegis_validation.cli --all</code>.
          </div>
        )}
        {!report && !err && <div className="banner">Loading validation report…</div>}
        {report && tab === "overview" && <Overview r={report} />}
        {report && tab === "investigation" && <Investigation r={report} />}
        {report && tab === "graph" && <NetworkGraph r={report} />}
        {report && tab === "decision" && <Decision r={report} />}
        {report && tab === "memory" && <Memory r={report} />}
        {report && tab === "benchmarks" && <Benchmarks r={report} />}
      </main>
    </div>
  );
}
