import type { ValidationReport } from "../types";
import { Card, Tile, Bool } from "../ui";

export function Memory({ r }: { r: ValidationReport }) {
  const m = r.e2e?.engine7_memory;
  if (!m) return <div className="view"><h1>Memory</h1><p className="mut-text">No scenario loaded.</p></div>;
  return (
    <div className="view">
      <h1>Episodic Memory</h1>
      <p className="lede">
        Engine 7 recalls prior incident experience. Only <b>verified</b> outcomes are retrievable
        (the contamination guard); the recalled precedent assists an unsure investigator.
      </p>

      <Card title="Recall" subtitle={`query incident — true kind: ${m.query_true_kind}`}>
        <div className="tiles">
          <Tile label="Verified episodes in store" value={m.store_usable_episodes} />
          <Tile label="Memory vote" value={m.memory_vote ?? "— (no confident precedent)"}
            hint={`confidence ${m.vote_confidence}`} />
        </div>
        <Bool v={m.vote_matches_truth} t="recall matches ground truth" f="recall differs from ground truth" />
      </Card>

      <Card title="Nearest precedent" subtitle="k-nearest verified incidents by evidence signature">
        <table className="tbl">
          <thead><tr><th>#</th><th>Recalled kind</th><th>Distance</th></tr></thead>
          <tbody>
            {(m.retrieved_neighbours ?? []).map((n, i) => (
              <tr key={i}><td>{i + 1}</td><td>{n.kind}</td><td>{n.distance}</td></tr>
            ))}
            {(m.retrieved_neighbours ?? []).length === 0 && (
              <tr><td colSpan={3} className="mut-text">No verified precedent within range — the investigator keeps its own conclusion.</td></tr>
            )}
          </tbody>
        </table>
      </Card>

      <Card title="Safety">
        <p className="mut-text">
          Unverified agent conclusions are never promoted to labels; human corrections override
          stored labels; the usable set is versioned, so a degrading update (a contamination burst)
          can be rolled back to the last good snapshot.
        </p>
      </Card>
    </div>
  );
}
