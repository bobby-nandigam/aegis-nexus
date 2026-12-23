import type { ValidationReport } from "../types";
import { Card, Stat, boolChip, Chip } from "../ui";
import { ForecastRange, UpliftBars } from "../charts";

export function Decision({ r }: { r: ValidationReport }) {
  const f = r.e2e?.engine5_forecast, d = r.e2e?.engine6_decision;
  if (!f || !d) return <div className="page"><div className="page-h"><h1>Prediction & Decision</h1></div>
    <div className="banner">No scenario loaded.</div></div>;

  return (
    <div className="page">
      <div className="page-h">
        <h1>Prediction & Decision</h1>
        <p>The world model forecasts near-future stress; the decision engine estimates the
          incremental uplift of each action, and a deterministic policy layer bounds execution.</p>
      </div>

      <Card title="World-model forecast" sub="next-window failure rate — GRU 80% interval vs actual">
        {f.actual_fail_rate != null && f.gru_pred_fail_rate != null && f.gru_80pct_interval && (
          <ForecastRange actual={f.actual_fail_rate} gru={f.gru_pred_fail_rate}
            ar={f.ar_lite_pred_fail_rate ?? 0} interval={f.gru_80pct_interval} />
        )}
        <div className="foot-note">{f.example}</div>
      </Card>

      <div className="split">
        <Card title="Counterfactual uplift" sub="estimated incremental effect vs no action">
          {d.estimated_uplift && <UpliftBars uplift={d.estimated_uplift} recommended={d.recommended} />}
          <div className="foot-note">
            Positive (blue) helps, negative (red) harms. A payment succeeding after an action is
            never, by itself, treated as proof the action caused it.
          </div>
        </Card>

        <div>
          <div className="grid k1" style={{ display: "grid", gap: 14 }}>
            <Stat label="Recommended" sm value={d.recommended} />
            <Stat label="Executed after policy" sm value={d.executed_after_policy}
              hint={d.policy_note} />
            <Stat label="Oracle-best" sm value={d.oracle_best} />
          </div>
          <Card title="Policy decision">
            <div style={{ marginBottom: 10 }}>
              {boolChip(d.recommended_matches_oracle, "matches oracle-best", "differs from oracle-best")}
            </div>
            <p className="muted" style={{ margin: 0 }}>
              The learned engine only proposes; a deterministic layer (safety allowlist, minimum-uplift
              gate, rate limit) decides what runs. <Chip tone="neu">simulated execution</Chip>
            </p>
          </Card>
        </div>
      </div>
    </div>
  );
}
