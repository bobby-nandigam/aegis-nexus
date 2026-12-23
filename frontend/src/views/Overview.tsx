import type { ValidationReport } from "../types";
import { Card, Tile } from "../ui";

export function Overview({ r }: { r: ValidationReport }) {
  const e = r.e2e;
  const p = r.perf;
  const b = r.benchmark;
  return (
    <div className="view">
      <h1>Network Console</h1>
      <p className="lede">
        Live-scenario snapshot of the AEGIS Nexus intelligence stack. Figures are actual engine
        outputs from the end-to-end run{e ? ` (seed ${e.seed}, scenario ` : ""}
        {e && <code>{e.scenario}</code>}{e ? ")" : ""}.
      </p>

      <div className="tiles">
        {e && <Tile label="Merchants in network" value={e.engine2_representation.total_merchants} />}
        {e && (
          <Tile
            label="Merchants impacted"
            value={e.engine2_representation.anomalous_merchants}
            hint={`breadth ${e.engine2_representation.breadth}`}
          />
        )}
        {e && (
          <Tile
            label="Active incident"
            value={e.engine4_investigation.hypothesis}
            hint={`confidence ${e.engine4_investigation.confidence}`}
          />
        )}
        {b && (
          <Tile
            label="CI-clear AI wins"
            value={`${b.summary.ci_clear_wins}/${b.summary.ablations}`}
            hint="ablations #1–#6"
          />
        )}
      </div>

      {p && (
        <Card title="Platform performance" subtitle="measured on this machine">
          <div className="tiles">
            <Tile label="Simulator" value={`${p.simulator.events_per_s.toLocaleString()}/s`} hint="events generated" />
            <Tile label="Investigation" value={`${p.investigation.ms_per_case} ms`} hint="per case" />
            <Tile label="World-model train" value={`${p.world_model.fit_seconds}s`} hint={`${p.world_model.train_pairs} pairs`} />
            <Tile label="Memory retrieval" value={`${p.memory.us_per_query} µs`} hint="per query" />
          </div>
        </Card>
      )}

      <Card title="Merchant portal" subtitle="per-tenant view">
        <p className="mut-text">
          Each merchant sees only its own tenant's events and incidents — tenant-scoped reads are
          enforced in the Go core and verified by integration tests (unknown tenant → 0 rows, no
          cross-tenant leakage). The learned engines operate on pseudonymous behavioural signals
          only, never entity or routing identifiers.
        </p>
      </Card>
    </div>
  );
}
