import type { ValidationReport } from "../types";
import { Card, Bool } from "../ui";

export function Investigation({ r }: { r: ValidationReport }) {
  const m4 = r.e2e?.engine4_investigation;
  if (!m4) return <div className="view"><h1>Investigation</h1><p className="mut-text">No scenario loaded.</p></div>;
  return (
    <div className="view">
      <h1>Investigation Workspace</h1>
      <p className="lede">
        The autonomous investigator (Engine 4) forms a root-cause hypothesis grounded in read-only
        evidence, and answers “insufficient evidence” rather than guess.
      </p>

      <Card title="Conclusion" subtitle={`ground truth: ${m4.ground_truth}`}>
        <div className="concl">
          <div className="concl-main">
            <div className="hyp">{m4.hypothesis}</div>
            <div className="conf">
              confidence <b>{m4.confidence.toFixed(2)}</b>
              {m4.abstained && <span className="badge mut" style={{ marginLeft: 8 }}>abstained</span>}
            </div>
          </div>
          <Bool v={m4.correct} t="matches ground truth" f="differs from ground truth" />
        </div>
      </Card>

      <Card title="Evidence cited" subtitle="every conclusion is grounded">
        <table className="tbl">
          <thead><tr><th>Signal</th><th>Value</th><th>Citation</th></tr></thead>
          <tbody>
            {m4.evidence.map((e, i) => (
              <tr key={i}><td><code>{e.name}</code></td><td>{e.value}</td><td className="mut-text">{e.citation}</td></tr>
            ))}
          </tbody>
        </table>
      </Card>

      <Card title="Reasoning trace">
        <ol className="trace">{m4.reasoning.map((s, i) => <li key={i}>{s}</li>)}</ol>
        {m4.contradictions.length > 0 && (
          <div className="contra">
            <div className="contra-h">Contradictions detected</div>
            <ul>{m4.contradictions.map((c, i) => <li key={i}>{c}</li>)}</ul>
          </div>
        )}
      </Card>
    </div>
  );
}
