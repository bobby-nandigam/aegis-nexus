import type { CI } from "./types";

export function Card({ title, subtitle, children }: {
  title: string; subtitle?: string; children: React.ReactNode;
}) {
  return (
    <section className="card">
      <header className="card-h">
        <h3>{title}</h3>
        {subtitle && <span className="card-sub">{subtitle}</span>}
      </header>
      <div className="card-body">{children}</div>
    </section>
  );
}

export function Tile({ label, value, hint }: { label: string; value: React.ReactNode; hint?: string }) {
  return (
    <div className="tile">
      <div className="tile-v">{value}</div>
      <div className="tile-l">{label}</div>
      {hint && <div className="tile-h">{hint}</div>}
    </div>
  );
}

export function Verdict({ v }: { v: string }) {
  const cls = v === "CI-clear win" ? "ok" : v === "CI-worse" ? "bad" : "mut";
  return <span className={`badge ${cls}`}>{v}</span>;
}

export function Bool({ v, t = "yes", f = "no" }: { v?: boolean; t?: string; f?: string }) {
  return <span className={`badge ${v ? "ok" : "bad"}`}>{v ? t : f}</span>;
}

export function delta(ci?: CI): string {
  if (!ci || ci.mean == null) return "—";
  if (ci.ci_low == null || ci.ci_high == null) return `${ci.mean >= 0 ? "+" : ""}${ci.mean.toFixed(3)} (n=${ci.n})`;
  return `${ci.mean >= 0 ? "+" : ""}${ci.mean.toFixed(3)} [${ci.ci_low.toFixed(3)}, ${ci.ci_high.toFixed(3)}]`;
}
