import { useEffect, useState } from "react";
import type { ValidationReport } from "./types";
import { Overview } from "./views/Overview";
import { Investigation } from "./views/Investigation";
import { NetworkGraph } from "./views/NetworkGraph";
import { Decision } from "./views/Decision";
import { Memory } from "./views/Memory";
import { Benchmarks } from "./views/Benchmarks";
import { IconConsole, IconSearch, IconGraph, IconBolt, IconClock, IconBars } from "./icons";

const NAV = [
  { group: "Operate", items: [
    { id: "overview", label: "Network Console", Icon: IconConsole },
    { id: "investigation", label: "Investigation", Icon: IconSearch },
    { id: "graph", label: "Network Graph", Icon: IconGraph },
  ]},
  { group: "Act & Learn", items: [
    { id: "decision", label: "Prediction & Decision", Icon: IconBolt },
    { id: "memory", label: "Memory", Icon: IconClock },
  ]},
  { group: "Validate", items: [
    { id: "benchmarks", label: "Benchmarks", Icon: IconBars },
  ]},
] as const;

type TabId = "overview" | "investigation" | "graph" | "decision" | "memory" | "benchmarks";

export function App() {
  const [report, setReport] = useState<ValidationReport | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [tab, setTab] = useState<TabId>("overview");

  useEffect(() => {
    fetch("./data/validation_report.json")
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`HTTP ${r.status}`))))
      .then(setReport).catch((e) => setErr(String(e)));
  }, []);

  const e = report?.e2e;
  return (
    <div className="shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark">◈</div>
          <div>
            <div className="brand-t">AEGIS Nexus</div>
            <div className="brand-s">Payment Network Intelligence</div>
          </div>
        </div>
        <div className="topbar-mid">
          {e && (
            <span className="inc">
              <span className="chip ser" style={{ padding: "2px 8px" }}><span className="dot" />active incident</span>
              <b>{e.scenario}</b>
              <span className="muted">· seed {e.seed}</span>
            </span>
          )}
        </div>
        <div className="topbar-right">
          <span className="env">● SIMULATED DATA</span>
        </div>
      </header>

      <aside className="side">
        {NAV.map((g) => (
          <div className="nav-group" key={g.group}>
            <div className="grp-l">{g.group}</div>
            {g.items.map(({ id, label, Icon }) => (
              <button key={id} className={tab === id ? "nav on" : "nav"} onClick={() => setTab(id as TabId)}>
                <Icon /> {label}
              </button>
            ))}
          </div>
        ))}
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
