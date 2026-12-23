import type { CI } from "./types";

export function Stat({ label, value, hint, sm }: {
  label: string; value: React.ReactNode; hint?: React.ReactNode; sm?: boolean;
}) {
  return (
    <div className="stat">
      <div className="l">{label}</div>
      <div className={sm ? "v sm num" : "v num"}>{value}</div>
      {hint && <div className="h">{hint}</div>}
    </div>
  );
}

export function Card({ title, sub, right, children, pad = true }: {
  title: string; sub?: string; right?: React.ReactNode; children: React.ReactNode; pad?: boolean;
}) {
  return (
    <section className="card">
      <header className="card-h">
        <div><span className="ht">{title}</span>{sub && <span className="hs"> · {sub}</span>}</div>
        {right}
      </header>
      <div className={pad ? "card-b" : ""}>{children}</div>
    </section>
  );
}

type Tone = "good" | "crit" | "warn" | "ser" | "neu" | "acc";
export function Chip({ tone, children }: { tone: Tone; children: React.ReactNode }) {
  return <span className={`chip ${tone}`}><span className="dot" />{children}</span>;
}

export function verdictChip(v: string) {
  const tone: Tone = v === "CI-clear win" ? "good" : v === "CI-worse" ? "crit" : "neu";
  return <Chip tone={tone}>{v}</Chip>;
}

export function boolChip(v: boolean | undefined, t: string, f: string) {
  return <Chip tone={v ? "good" : "crit"}>{v ? t : f}</Chip>;
}

export function delta(ci?: CI): string {
  if (!ci || ci.mean == null) return "—";
  const m = `${ci.mean >= 0 ? "+" : ""}${ci.mean.toFixed(3)}`;
  if (ci.ci_low == null || ci.ci_high == null) return `${m} (n=${ci.n})`;
  return `${m} [${ci.ci_low.toFixed(3)}, ${ci.ci_high.toFixed(3)}]`;
}
