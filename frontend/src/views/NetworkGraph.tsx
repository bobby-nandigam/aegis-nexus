import type { ValidationReport } from "../types";
import { Card, Tile } from "../ui";

export function NetworkGraph({ r }: { r: ValidationReport }) {
  const m3 = r.e2e?.engine3_cross_merchant;
  const m2 = r.e2e?.engine2_representation;
  if (!m3 || !m2) return <div className="view"><h1>Network Graph</h1><p className="mut-text">No scenario loaded.</p></div>;

  // A simple honest schematic: `detected` coherent merchants drawn as a connected
  // cluster, the rest of the network as unaffected nodes. Positions are cosmetic.
  const total = m2.total_merchants;
  const affected = m3.detected_coherent_merchants;
  const nodes = Array.from({ length: Math.min(total, 60) }, (_, i) => i);
  const R = 150, cx = 180, cy = 170;

  return (
    <div className="view">
      <h1>Network Graph</h1>
      <p className="lede">
        Cross-merchant discovery (Engines 2–3): a signature-coherent graph that separates one shared
        cause from a coincidental co-anomaly.
      </p>

      <div className="split">
        <Card title="Co-anomaly graph" subtitle="schematic — affected cluster highlighted">
          <svg viewBox="0 0 360 340" className="graph">
            {nodes.map((i) => {
              const a = (2 * Math.PI * i) / Math.min(total, 60);
              const x = cx + R * Math.cos(a), y = cy + R * Math.sin(a);
              const hot = i < affected;
              return <circle key={i} cx={x} cy={y} r={hot ? 7 : 4}
                className={hot ? "node hot" : "node"} />;
            })}
            {/* edges within the coherent community */}
            {nodes.slice(0, affected).map((i) =>
              nodes.slice(0, affected).filter((j) => j > i).map((j) => {
                const ai = (2 * Math.PI * i) / Math.min(total, 60);
                const aj = (2 * Math.PI * j) / Math.min(total, 60);
                return <line key={`${i}-${j}`} className="edge"
                  x1={cx + R * Math.cos(ai)} y1={cy + R * Math.sin(ai)}
                  x2={cx + R * Math.cos(aj)} y2={cy + R * Math.sin(aj)} />;
              })
            )}
          </svg>
        </Card>

        <div>
          <div className="tiles col">
            <Tile label="Verdict" value={m3.verdict} />
            <Tile label="Signature agreement" value={m3.signature_agreement} hint="pairwise cosine (shared ⇒ high)" />
            <Tile label="Coherent community" value={m3.largest_community} hint="merchants" />
            <Tile label="Jaccard vs ground truth" value={m3.jaccard_vs_truth} />
          </div>
          <Card title="Privacy">
            <p className="mut-text">
              The graph is built from pseudonymous behavioural signatures only — never routing or
              entity identifiers. Cross-merchant signals respect tenant boundaries.
            </p>
          </Card>
        </div>
      </div>
    </div>
  );
}
