import type { ValidationReport } from "../types";
import { Card, Tile, Bool } from "../ui";

export function Decision({ r }: { r: ValidationReport }) {
  const f = r.e2e?.engine5_forecast;
  const d = r.e2e?.engine6_decision;
  if (!f || !d) return <div className="view"><h1>Prediction & Decision</h1><p className="mut-text">No scenario loaded.</p></div>;

  const actions = d.estimated_uplift ? Object.keys(d.estimated_uplift) : [];
  const maxU = actions.length ? Math.max(0.001, ...actions.map((a) => Math.abs(d.estimated_uplift![a]))) : 1;

  return (
    <div className="view">
      <h1>Prediction & Decision</h1>
      <p className="lede">
        The world model (Engine 5) forecasts near-future stress; the decision engine (Engine 6)
        estimates the incremental uplift of each action, and a deterministic policy layer bounds
        what executes.
      </p>

      <Card title="World-model forecast" subtitle={f.example}>
        <div className="tiles">
          <Tile label="Actual next-window failure" value={f.actual_fail_rate} />
          <Tile label="GRU forecast" value={f.gru_pred_fail_rate}
            hint={f.gru_80pct_interval ? `80% interval [${f.gru_80pct_interval[0]}, ${f.gru_80pct_interval[1]}]` : undefined} />
          <Tile label="AR-lite forecast" value={f.ar_lite_pred_fail_rate} />
        </div>
      </Card>

      <Card title="Counterfactual uplift per action" subtitle="estimated incremental effect vs no action">
        <div className="bars">
          {actions.map((a) => {
            const v = d.estimated_uplift![a];
            const w = (Math.abs(v) / maxU) * 100;
            const chosen = a === d.recommended;
            return (
              <div key={a} className="bar-row">
                <div className={chosen ? "bar-k on" : "bar-k"}>{a}{chosen ? " ◄" : ""}</div>
                <div className="bar-track">
                  <div className={v >= 0 ? "bar pos" : "bar neg"} style={{ width: `${w}%` }} />
                </div>
                <div className="bar-v">{v >= 0 ? "+" : ""}{v.toFixed(3)}</div>
              </div>
            );
          })}
        </div>
        <p className="mut-text">
          A payment succeeding after an action is never, by itself, treated as proof the action
          caused it — uplift is estimated against the confounded logging policy.
        </p>
      </Card>

      <Card title="Policy-bounded decision">
        <div className="tiles">
          <Tile label="Recommended" value={d.recommended} />
          <Tile label="Executed (after policy)" value={d.executed_after_policy} hint={d.policy_note} />
          <Tile label="Oracle-best" value={d.oracle_best} />
        </div>
        <Bool v={d.recommended_matches_oracle} t="matches the oracle-best action" f="differs from oracle-best" />
      </Card>
    </div>
  );
}
