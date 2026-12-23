import type { ValidationReport } from "../types";
import { Stat, Card, Chip } from "../ui";

const PIPE = [
  { n: "E1", t: "Representation" }, { n: "E2–3", t: "Cross-merchant" },
  { n: "E4", t: "Investigation" }, { n: "E5", t: "World model" },
  { n: "E6", t: "Decision" }, { n: "E7", t: "Memory" },
];

export function Overview({ r }: { r: ValidationReport }) {
  const e = r.e2e, p = r.perf, b = r.benchmark;
  return (
    <div className="page">
      <div className="page-h">
        <h1>Network Console</h1>
        <p>Live snapshot of the intelligence stack. Every figure is an actual engine output from the
          end-to-end run{e ? ` — seed ${e.seed}, incident ` : ""}{e && <code>{e.scenario}</code>}{e ? "." : "."}</p>
      </div>

      <div className="grid k4">
        {e && <Stat label="Merchants" value={e.engine2_representation.total_merchants} hint="in network" />}
        {e && <Stat label="Impacted" value={e.engine2_representation.anomalous_merchants}
          hint={`breadth ${e.engine2_representation.breadth}`} />}
        {e && <Stat label="Root cause" sm value={e.engine4_investigation.hypothesis}
          hint={<>confidence {e.engine4_investigation.confidence}</>} />}
        {b && <Stat label="AI-native wins" value={`${b.summary.ci_clear_wins}/${b.summary.ablations}`}
          hint="CI-clear ablations" />}
      </div>

      <Card title="Engine pipeline" sub="M2 → M6 · this incident" pad>
        <div className="pipe">
          {PIPE.map((s) => (
            <div className="step" key={s.n}>
              <div className="n">{s.n}</div><div className="t">{s.t}</div>
              <div className="s"><Chip tone="good">active</Chip></div>
            </div>
          ))}
        </div>
      </Card>

      {p && (
        <Card title="Platform performance" sub="measured on this machine">
          <div className="grid k4">
            <Stat label="Simulator" value={`${(p.simulator.events_per_s / 1000).toFixed(0)}k/s`} hint="events generated" />
            <Stat label="Investigation" value={`${p.investigation.ms_per_case}`} hint="ms / case" />
            <Stat label="World-model train" value={`${p.world_model.fit_seconds}s`} hint={`${p.world_model.train_pairs} pairs`} />
            <Stat label="Memory recall" value={`${p.memory.us_per_query}`} hint="µs / query" />
          </div>
        </Card>
      )}

      <Card title="Merchant portal" sub="per-tenant isolation">
        <p className="muted" style={{ margin: 0 }}>
          Each merchant sees only its own tenant's events and incidents — tenant-scoped reads are
          enforced in the Go core and verified by integration tests (unknown tenant → 0 rows, no
          cross-tenant leakage). The learned engines operate on pseudonymous behavioural signals
          only, never entity or routing identifiers.
        </p>
      </Card>
    </div>
  );
}
