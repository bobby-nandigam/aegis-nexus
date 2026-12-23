import type { ValidationReport } from "../types";
import { Card, Tile, Verdict, delta } from "../ui";

export function Benchmarks({ r }: { r: ValidationReport }) {
  const b = r.benchmark;
  const p = r.perf;
  if (!b) return <div className="view"><h1>Benchmarks</h1><p className="mut-text">No benchmark loaded.</p></div>;
  return (
    <div className="view">
      <h1>Benchmarks & Ablations</h1>
      <p className="lede">
        The AI-removal protocol: each engine ships a test that removes its learned component. A
        result is a “win” only when its 95% CI clears zero. Reported as measured — not inflated.
      </p>

      <div className="tiles">
        <Tile label="Ablations" value={b.summary.ablations} />
        <Tile label="CI-clear AI wins" value={b.summary.ci_clear_wins} />
        {b.quick && <Tile label="scale" value="quick" hint="reduced seeds (dev)" />}
      </div>

      <Card title="Systematic ablation summary" subtitle="Δ = full − ablated, mean ± 95% CI">
        <table className="tbl">
          <thead><tr><th>Engine</th><th>Ablation</th><th>Comparison</th><th>Metric</th><th>Δ</th><th>Verdict</th></tr></thead>
          <tbody>
            {b.rows.map((row, i) => (
              <tr key={i}>
                <td>{row.engine}</td>
                <td className="mut-text">{row.ablation}</td>
                <td><code>{row.comparison}</code></td>
                <td>{row.metric}{row.lower_better ? " ↓" : ""}</td>
                <td>{delta(row.delta)}</td>
                <td><Verdict v={row.verdict} /></td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="mut-text">
          CI-clear wins: autonomous investigation (M4 #3), the learned world model over no model
          (M5 #4) and the adaptive decision model over a fixed policy (M5 #5). The rest are
          reported exactly as measured — some not CI-clear, and #1 CI-worse than its hand-crafted
          baseline. Where a simpler system matches or beats a learned one, that is the finding.
        </p>
      </Card>

      {p && (
        <Card title="Performance" subtitle="measured on this machine">
          <table className="tbl">
            <tbody>
              <tr><td>Simulator event generation</td><td>{p.simulator.events_per_s.toLocaleString()} events/s</td></tr>
              <tr><td>Investigation (M4)</td><td>{p.investigation.ms_per_case} ms/case</td></tr>
              <tr><td>World-model training (M5)</td><td>{p.world_model.fit_seconds}s · {p.world_model.train_pairs} pairs</td></tr>
              <tr><td>Memory retrieval (M6)</td><td>{p.memory.us_per_query} µs/query</td></tr>
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}
