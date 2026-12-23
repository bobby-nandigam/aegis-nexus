import type { ValidationReport } from "../types";
import { Card, Stat, Chip } from "../ui";

export function NetworkGraph({ r }: { r: ValidationReport }) {
  const m3 = r.e2e?.engine3_cross_merchant, m2 = r.e2e?.engine2_representation;
  if (!m3 || !m2) return <div className="page"><div className="page-h"><h1>Network Graph</h1></div>
    <div className="banner">No scenario loaded.</div></div>;

  const total = Math.min(m2.total_merchants, 60);
  const affected = Math.min(m3.detected_coherent_merchants, total);
  const R = 118, cx = 160, cy = 150;
  const pos = (i: number) => {
    const a = (2 * Math.PI * i) / total - Math.PI / 2;
    return [cx + R * Math.cos(a), cy + R * Math.sin(a)];
  };
  const shared = m3.verdict.startsWith("one");

  return (
    <div className="page">
      <div className="page-h">
        <h1>Network Graph</h1>
        <p>Cross-merchant discovery: a signature-coherent graph that separates one shared cause
          from a coincidental co-anomaly — on pseudonymous signals only.</p>
      </div>

      <div className="split">
        <Card title="Co-anomaly graph" sub="affected cluster highlighted">
          <svg viewBox="0 0 320 300" className="chart" role="img" aria-label="merchant co-anomaly graph">
            {Array.from({ length: affected }).map((_, i) =>
              Array.from({ length: affected }).filter((_, j) => j > i).map((_, jj) => {
                const j = i + 1 + jj; const [x1, y1] = pos(i); const [x2, y2] = pos(j);
                return <line key={`${i}-${j}`} className="gedge" x1={x1} y1={y1} x2={x2} y2={y2} />;
              })
            )}
            {Array.from({ length: total }).map((_, i) => {
              const [x, y] = pos(i); const hot = i < affected;
              return <circle key={i} cx={x} cy={y} r={hot ? 7 : 4} className={hot ? "gnode hot" : "gnode"} />;
            })}
          </svg>
          <div className="foot-note"><Chip tone="ser">{affected} coherent</Chip> &nbsp;
            <Chip tone="neu">{total - affected} unaffected</Chip></div>
        </Card>

        <div>
          <div className="grid k2">
            <Stat label="Verdict" sm value={shared ? "Shared incident" : "Coincidental"} />
            <Stat label="Agreement" value={m3.signature_agreement} hint="pairwise cosine" />
            <Stat label="Community" value={m3.largest_community} hint="merchants" />
            <Stat label="Jaccard" value={m3.jaccard_vs_truth} hint="vs ground truth" />
          </div>
          <Card title="Why this is one cause">
            <p className="muted" style={{ margin: 0 }}>
              A high signature-agreement across a coherent community indicates a single shared root
              cause; co-timed but signature-diverse anomalies are rejected as a coincidental storm.
              Cross-merchant signals respect tenant boundaries and carry no routing identifiers.
            </p>
          </Card>
        </div>
      </div>
    </div>
  );
}
