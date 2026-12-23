import type { ValidationReport } from "../types";
import { Card, boolChip, Chip } from "../ui";

export function Investigation({ r }: { r: ValidationReport }) {
  const m4 = r.e2e?.engine4_investigation;
  if (!m4) return <Empty />;
  return (
    <div className="page">
      <div className="page-h">
        <h1>Investigation Workspace</h1>
        <p>The autonomous investigator forms a root-cause hypothesis grounded in read-only evidence,
          and answers “insufficient evidence” rather than guess.</p>
      </div>

      <Card title="Conclusion" sub={`ground truth: ${m4.ground_truth}`}>
        <div className="concl">
          <div>
            <div className="concl hyp num">{m4.hypothesis}</div>
            <div className="sub">confidence {m4.confidence.toFixed(2)}{m4.abstained && " · abstained"}</div>
          </div>
          {boolChip(m4.correct, "matches ground truth", "differs from ground truth")}
        </div>
      </Card>

      <div className="split">
        <Card title="Evidence cited" sub="every conclusion is grounded">
          <table className="tbl">
            <thead><tr><th>Signal</th><th className="r">Value</th><th>Citation</th></tr></thead>
            <tbody>
              {m4.evidence.map((ev, i) => (
                <tr key={i}><td><code>{ev.name}</code></td><td className="r num">{ev.value}</td>
                  <td className="muted">{ev.citation}</td></tr>
              ))}
            </tbody>
          </table>
        </Card>

        <Card title="Reasoning trace">
          <ol className="trace">{m4.reasoning.map((s, i) => <li key={i}>{s}</li>)}</ol>
          {m4.contradictions.length > 0 && (
            <div className="contra">
              <div className="h">⚠ Contradictions detected</div>
              <ul style={{ margin: 0, paddingLeft: 18 }}>{m4.contradictions.map((c, i) => <li key={i}>{c}</li>)}</ul>
            </div>
          )}
          <div className="foot-note">
            Reasoner is pluggable — an LLM reasoner can drop behind the same interface; whichever
            scores best is chosen. <Chip tone="neu">offline · deterministic</Chip>
          </div>
        </Card>
      </div>
    </div>
  );
}

function Empty() {
  return <div className="page"><div className="page-h"><h1>Investigation Workspace</h1></div>
    <div className="banner">No scenario loaded.</div></div>;
}
