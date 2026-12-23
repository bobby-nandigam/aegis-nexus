import type { ValidationReport } from "../types";
import { Card, Stat, boolChip, Chip } from "../ui";

export function Memory({ r }: { r: ValidationReport }) {
  const m = r.e2e?.engine7_memory;
  if (!m) return <div className="page"><div className="page-h"><h1>Memory</h1></div>
    <div className="banner">No scenario loaded.</div></div>;
  const nbrs = m.retrieved_neighbours ?? [];
  return (
    <div className="page">
      <div className="page-h">
        <h1>Episodic Memory</h1>
        <p>The system recalls prior incident experience. Only <b>verified</b> outcomes are
          retrievable — the contamination guard — and recalled precedent assists an unsure investigator.</p>
      </div>

      <div className="grid k3">
        <Stat label="Verified in store" value={m.store_usable_episodes ?? "—"} hint="usable episodes" />
        <Stat label="Recall" sm value={m.memory_vote ?? "no confident match"}
          hint={`confidence ${m.vote_confidence}`} />
        <Stat label="Query truth" sm value={m.query_true_kind ?? "—"} />
      </div>

      <Card title="Nearest precedent" sub="k-nearest verified incidents by evidence signature"
        right={boolChip(m.vote_matches_truth, "recall matches truth", "recall differs")}>
        <table className="tbl">
          <thead><tr><th>#</th><th>Recalled incident kind</th><th className="r">Distance</th></tr></thead>
          <tbody>
            {nbrs.map((n, i) => (
              <tr key={i}><td className="muted">{i + 1}</td><td>{n.kind}</td>
                <td className="r num">{n.distance}</td></tr>
            ))}
            {nbrs.length === 0 && <tr><td colSpan={3} className="muted">
              No verified precedent within range — the investigator keeps its own conclusion.</td></tr>}
          </tbody>
        </table>
      </Card>

      <Card title="Safety controls">
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 10 }}>
          <Chip tone="good">contamination guard</Chip>
          <Chip tone="good">human corrections</Chip>
          <Chip tone="good">versioned rollback</Chip>
        </div>
        <p className="muted" style={{ margin: 0 }}>
          Unverified agent conclusions are never promoted to labels; human corrections override
          stored labels; the usable set is versioned, so a degrading update (a contamination burst)
          can be rolled back to the last good snapshot.
        </p>
      </Card>
    </div>
  );
}
