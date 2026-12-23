// SVG charts on the data-viz reference palette. Forms chosen for the data:
// a single-window forecast is an INTERVAL plot (not a time series); action
// uplift is a DIVERGING bar; each ablation delta is shown on its OWN zero-scale
// (the deltas are in different units, so they never share one axis).

const BLUE = "#257de0", RED = "#dc3c3d", INK = "#141922", INK2 = "#5b6675", INK3 = "#8a94a3";
const BAND = "#cce3fd", ORANGE = "#f47230";

/* Forecast: 80% interval band + GRU point + AR-lite point + Actual, on a 0→max line. */
export function ForecastRange({ actual, gru, ar, interval }: {
  actual: number; gru: number; ar: number; interval: [number, number];
}) {
  const W = 600, H = 132, padL = 16, padR = 16, y = 64;
  const max = Math.max(actual, gru, ar, interval[1]) * 1.25 || 1;
  const x = (v: number) => padL + (v / max) * (W - padL - padR);
  const ticks = Array.from({ length: 6 }, (_, i) => (max * i) / 5);
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="chart" role="img"
      aria-label={`Forecast interval: actual ${actual}, GRU ${gru}, AR-lite ${ar}`}>
      {ticks.map((t, i) => (
        <g key={i}>
          <line className="grid-l" x1={x(t)} y1={28} x2={x(t)} y2={y + 6} />
          <text className="tick" x={x(t)} y={H - 8} textAnchor="middle">{t.toFixed(2)}</text>
        </g>
      ))}
      <line className="axis" x1={padL} y1={y + 6} x2={W - padR} y2={y + 6} />
      {/* 80% prediction interval band */}
      <rect x={x(interval[0])} y={y - 11} width={Math.max(2, x(interval[1]) - x(interval[0]))} height={22}
        rx={4} fill={BAND}><title>GRU 80% interval [{interval[0]}, {interval[1]}]</title></rect>
      {/* GRU mean */}
      <line x1={x(gru)} y1={y - 15} x2={x(gru)} y2={y + 15} stroke={BLUE} strokeWidth={2.5} strokeLinecap="round">
        <title>GRU forecast {gru}</title></line>
      <text className="lbl strong" x={x(gru)} y={y - 22} textAnchor="middle" fill={BLUE}>GRU {gru}</text>
      {/* AR-lite */}
      <circle cx={x(ar)} cy={y} r={5} fill="#fff" stroke={ORANGE} strokeWidth={2.5}><title>AR-lite {ar}</title></circle>
      <text className="lbl" x={x(ar)} y={y + 30} textAnchor="middle" fill={ORANGE}>AR {ar}</text>
      {/* Actual */}
      <circle cx={x(actual)} cy={y} r={6} fill={INK}><title>Actual {actual}</title></circle>
      <text className="lbl strong" x={x(actual)} y={y + 30} textAnchor="middle">actual {actual}</text>
    </svg>
  );
}

/* Diverging horizontal uplift bars; positive=blue, negative=red; zero in the middle. */
export function UpliftBars({ uplift, recommended }: {
  uplift: Record<string, number>; recommended?: string;
}) {
  const rows = Object.entries(uplift);
  const maxAbs = Math.max(0.001, ...rows.map(([, v]) => Math.abs(v)));
  const W = 560, rowH = 34, padX = 120, mid = padX + (W - padX - 56) / 2, half = (W - padX - 56) / 2;
  const H = rows.length * rowH + 12;
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="chart" role="img" aria-label="Estimated uplift per action">
      <line className="zero" x1={mid} y1={6} x2={mid} y2={H - 6} />
      {rows.map(([k, v], i) => {
        const yc = 12 + i * rowH + rowH / 2 - 6;
        const w = (Math.abs(v) / maxAbs) * half;
        const on = k === recommended;
        return (
          <g key={k}>
            <text className={on ? "lbl strong" : "lbl"} x={padX - 10} y={yc + 4} textAnchor="end"
              fill={on ? "#1757ac" : INK2}>{on ? "▸ " : ""}{k}</text>
            <rect x={v >= 0 ? mid : mid - w} y={yc - 7} width={Math.max(1.5, w)} height={14} rx={4}
              fill={v >= 0 ? BLUE : RED} opacity={on ? 1 : 0.82}>
              <title>{k}: {v >= 0 ? "+" : ""}{v.toFixed(3)}</title></rect>
            <text className="barv" x={W - 8} y={yc + 4} textAnchor="end" fill={INK}>
              {v >= 0 ? "+" : ""}{v.toFixed(3)}</text>
          </g>
        );
      })}
    </svg>
  );
}

/* Per-row self-scaled CI vs zero (each ablation delta is its own unit). */
export function CICell({ mean, lo, hi, verdict }: {
  mean: number | null; lo: number | null; hi: number | null; verdict: string;
}) {
  const W = 150, H = 26, cx = W / 2;
  if (mean == null || lo == null || hi == null) return <svg viewBox={`0 0 ${W} ${H}`} className="chart" />;
  const span = Math.max(Math.abs(lo), Math.abs(hi), 0.01) * 1.15;
  const x = (v: number) => cx + (v / span) * (cx - 8);
  const col = verdict === "CI-clear win" ? "#0aac23" : verdict === "CI-worse" ? RED : INK3;
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="chart" role="img" aria-label={`delta ${mean}`}>
      <line className="zero" x1={cx} y1={3} x2={cx} y2={H - 3} />
      <line x1={x(lo)} y1={H / 2} x2={x(hi)} y2={H / 2} stroke={col} strokeWidth={2} strokeLinecap="round" opacity={0.5}>
        <title>95% CI [{lo.toFixed(3)}, {hi.toFixed(3)}]</title></line>
      <line x1={x(lo)} y1={H / 2 - 4} x2={x(lo)} y2={H / 2 + 4} stroke={col} strokeWidth={2} strokeLinecap="round" />
      <line x1={x(hi)} y1={H / 2 - 4} x2={x(hi)} y2={H / 2 + 4} stroke={col} strokeWidth={2} strokeLinecap="round" />
      <circle cx={x(mean)} cy={H / 2} r={4.5} fill={col}><title>Δ {mean.toFixed(3)}</title></circle>
    </svg>
  );
}
