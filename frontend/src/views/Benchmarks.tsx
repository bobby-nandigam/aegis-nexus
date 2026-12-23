import type { ValidationReport } from "../types";
import { Card, Stat, verdictChip } from "../ui";
import { CICell } from "../charts";

export function Benchmarks({ r }: { r: ValidationReport }) {
  const b = r.benchmark, p = r.perf;
  if (!b) return <div className="page"><div className="page-h"><h1>Benchmarks</h1></div>
    <div className="banner">No benchmark loaded.</div></div>;
  const worse = b.rows.filter((x) => x.verdict === "CI-worse").length;
  const nc = b.rows.length - b.summary.ci_clear_wins - worse;

  return (
    <div className="page">
      <div className="page-h">
        <h1>Benchmarks & Ablations</h1>
        <p>The AI-removal protocol: each engine ships a test that removes its learned component.
          A result is a “win” only when its 95% CI clears zero — reported as measured, not inflated.</p>
      </div>

      <div className="grid k3">
        <Stat label="CI-clear wins" value={`${b.summary.ci_clear_wins}/${b.summary.ablations}`} hint="#3 · #4 · #5" />
        <Stat label="Not CI-clear" value={nc} hint="directional only" />
        <Stat label="CI-worse" value={worse} hint="simpler system wins" />
      </div>

      <Card title="Systematic ablation summary" sub="Δ = full − ablated · mean ± 95% CI · each delta on its own scale">
        <table className="tbl">
          <thead><tr><th>Engine</th><th>Removed</th><th>Metric</th><th>Δ (full − ablated)</th>
            <th>Effect vs 0</th><th>Verdict</th></tr></thead>
          <tbody>
            {b.rows.map((row, i) => (
              <tr key={i}>
                <td style={{ fontWeight: 600 }}>{row.engine}</td>
                <td className="muted">{row.ablation}</td>
                <td><code>{row.metric}{row.lower_better ? " ↓" : ""}</code></td>
                <td className="num">{fmt(row.delta)}</td>
                <td><CICell mean={row.delta.mean} lo={row.delta.ci_low} hi={row.delta.ci_high} verdict={row.verdict} /></td>
                <td>{verdictChip(row.verdict)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="foot-note">
          CI-clear wins: autonomous investigation (#3), the learned world model over no model (#4),
          and the adaptive decision model over a fixed policy (#5). Representation (#1) is CI-worse
          than its hand-crafted baseline; the learned graph (#2) and episodic memory (#6) are not
          CI-clear at this scale. Where a simpler system wins, that is the finding.
        </div>
      </Card>

      {p && (
        <Card title="Performance" sub="measured on this machine">
          <table className="tbl">
            <tbody>
              <PerfRow k="Simulator event generation" v={`${p.simulator.events_per_s.toLocaleString()} events/s`} />
              <PerfRow k="Investigation (M4)" v={`${p.investigation.ms_per_case} ms / case`} />
              <PerfRow k="World-model training (M5)" v={`${p.world_model.fit_seconds}s · ${p.world_model.train_pairs} pairs`} />
              <PerfRow k="Memory retrieval (M6)" v={`${p.memory.us_per_query} µs / query`} />
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}

function PerfRow({ k, v }: { k: string; v: string }) {
  return <tr><td>{k}</td><td className="r num">{v}</td></tr>;
}
function fmt(ci: { mean: number | null; ci_low: number | null; ci_high: number | null }) {
  if (ci.mean == null) return "—";
  const m = `${ci.mean >= 0 ? "+" : ""}${ci.mean.toFixed(3)}`;
  if (ci.ci_low == null || ci.ci_high == null) return m;
  return `${m} [${ci.ci_low.toFixed(2)}, ${ci.ci_high.toFixed(2)}]`;
}
