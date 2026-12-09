// Charts for the slides (ADR-0053). Plain HTML and SVG, sized in em so they scale with the slide;
// every chart carries its numbers as text, so none depends on colour alone.

// One square per referee trial, a row per source, the passes filled.
export function TrialUnits({ rows }: { rows: { label: string; pass: number; reject: number }[] }) {
  return (
    <div className="ch-units" role="img" aria-label={rows.map((r) => `${r.label}: ${r.pass} passed, ${r.reject} rejected`).join("; ")}>
      {rows.map((r) => (
        <div key={r.label}>
          <span>{r.label}</span>
          <p>
            {Array.from({ length: r.pass }, (_, i) => <i key={`p${i}`} className="u-pass" title="passed" />)}
            {Array.from({ length: r.reject }, (_, i) => <i key={`r${i}`} title="rejected" />)}
          </p>
          <b>{r.pass > 0 ? `${r.pass} of ${r.pass + r.reject} passed` : `0 of ${r.reject}`}</b>
        </div>
      ))}
      <p className="ch-key"><span><i className="u-pass" />passed</span><span><i />rejected, reason kept</span></p>
    </div>
  );
}

// Gross against net Sharpe ratio per variant, on one axis with zero marked.
export function Dumbbell({ rows, lo = -1.4, hi = 0.6 }: { rows: { label: string; gross: number; net: number }[]; lo?: number; hi?: number }) {
  const W = 520, L = 84, R = 12, rowH = 25, top = 8, H = top + rows.length * rowH + 30;
  const x = (v: number) => L + ((v - lo) / (hi - lo)) * (W - L - R);
  const ticks = [-1.2, -0.8, -0.4, 0, 0.4];
  return (
    <svg className="ch-svg" viewBox={`0 0 ${W} ${H}`} role="img"
      aria-label={rows.map((r) => `${r.label}: gross ${r.gross.toFixed(2)}, net ${r.net.toFixed(2)}`).join("; ")}>
      {ticks.map((t) => (
        <g key={t}>
          <line x1={x(t)} x2={x(t)} y1={top - 4} y2={H - 24} className={t === 0 ? "ch-zero" : "ch-grid"} />
          <text x={x(t)} y={H - 10} className="ch-axis" textAnchor="middle">{t === 0 ? "0" : t.toFixed(1)}</text>
        </g>
      ))}
      {rows.map((r, i) => {
        const y = top + i * rowH + rowH / 2;
        return (
          <g key={r.label}>
            <text x={L - 10} y={y + 4} className="ch-lab" textAnchor="end">{r.label}</text>
            <line x1={x(r.gross)} x2={x(r.net)} y1={y} y2={y} className="ch-link" />
            <circle cx={x(r.gross)} cy={y} r={5} className="ch-gross"><title>{`gross ${r.gross.toFixed(2)}`}</title></circle>
            <circle cx={x(r.net)} cy={y} r={5} className="ch-net"><title>{`net ${r.net.toFixed(2)}`}</title></circle>
          </g>
        );
      })}
    </svg>
  );
}

// Twenty runs as twenty dots, filled where the outcome happened; the bar set before the run is a tick.
export function SeedStrip({ label, n, of, bar, bad }: { label: string; n: number; of: number; bar?: number; bad?: boolean }) {
  // bar: the count the condition needs (at least, or at most when bad); none when no bar was set.
  const ok = bar === undefined || (bad ? n <= bar : n >= bar);
  const rule = bar === undefined ? "no bar set" : `${bad ? "at most" : "at least"} ${bar}`;
  return (
    <div className={`ch-strip${bad ? " bad" : ""}`} role="img" aria-label={`${label}: ${n} of ${of}; ${rule}`}>
      <span>{label}</span>
      <p className={bar === undefined ? "" : "ticked"} style={bar === undefined ? undefined : { ["--tick" as string]: bad ? bar : bar - 1 }}>
        {Array.from({ length: of }, (_, i) => <i key={i} className={i < n ? "on" : ""} />)}
      </p>
      <b className={ok ? "" : "miss"}>{n} / {of}</b>
    </div>
  );
}

// The smallest p-value an exact sign-flip test over k time periods can give (1/2^k), on a log
// scale, against the pass bar: below the bar's period count nothing can pass, however strong.
export function PFloor({ max = 14, alpha = 0.025, marks }: { max?: number; alpha?: number; marks: { k: [number, number]; label: string }[] }) {
  const W = 560, L = 54, R = 10, top = 26, bot = 44, H = 250;
  const ymax = 4.5; // -log10 p
  const ks = Array.from({ length: max }, (_, i) => i + 1);
  const bw = (W - L - R) / max;
  const x = (k: number) => L + (k - 1) * bw;
  const y = (lp: number) => H - bot - (lp / ymax) * (H - bot - top);
  const yt: [number, string][] = [[Math.log10(1 / alpha), String(alpha)], [3, "0.001"], [4, "0.0001"]];
  return (
    <svg className="ch-svg" viewBox={`0 0 ${W} ${H}`} role="img"
      aria-label={`Smallest possible p-value by number of time periods; the bar ${alpha} needs at least ${ks.find((k) => 2 ** -k <= alpha)} periods`}>
      {yt.map(([v, l]) => (
        <g key={l}>
          <line x1={L} x2={W - R} y1={y(v)} y2={y(v)} className={l === String(alpha) ? "ch-bar-line" : "ch-grid"} />
          <text x={L - 6} y={y(v) + 4} className="ch-axis" textAnchor="end">{l}</text>
        </g>
      ))}
      <text x={L + 6} y={y(Math.log10(1 / alpha)) - 6} className="ch-note ch-bad">pass bar, p ≤ {alpha}</text>
      {marks.map((m) => (
        <g key={m.label}>
          <rect x={x(m.k[0]) + 1} y={top - 20} width={(m.k[1] - m.k[0] + 1) * bw - 2} height={H - bot - top + 20} className="ch-band" />
          <text x={x(m.k[0]) + ((m.k[1] - m.k[0] + 1) * bw) / 2} y={top - 8} className="ch-note" textAnchor="middle">{m.label}</text>
        </g>
      ))}
      {ks.map((k) => {
        const lp = Math.min(ymax, k * Math.log10(2));
        const can = 2 ** -k <= alpha;
        return (
          <g key={k}>
            <rect x={x(k) + bw * 0.2} y={y(lp)} width={bw * 0.6} height={y(0) - y(lp)} rx={2} className={can ? "ch-col on" : "ch-col"}>
              <title>{`${k} periods: smallest p = 1/${2 ** k}`}</title>
            </rect>
            <text x={x(k) + bw / 2} y={H - bot + 16} className="ch-axis" textAnchor="middle">{k}</text>
          </g>
        );
      })}
      <text x={L + (W - L - R) / 2} y={H - 6} className="ch-axis" textAnchor="middle">independent time periods</text>
    </svg>
  );
}

// Before and after, one pair of bars per measure, each measure on its own scale.
export function PairBars({ before, after, rows }: { before: string; after: string; rows: { label: string; a: number; b: number; max: number; fmt: (v: number) => string; better: "lower" | "higher" }[] }) {
  return (
    <div className="ch-pairs">
      <p className="ch-key"><span><i className="pb-a" />{before}</span><span><i className="pb-b" />{after}</span></p>
      {rows.map((r) => (
        <div key={r.label} role="img" aria-label={`${r.label}: ${r.fmt(r.a)} before, ${r.fmt(r.b)} after; ${r.better} is better`}>
          <span>{r.label} <em>({r.better} is better)</em></span>
          <p><i className="pb-a" style={{ width: `${(100 * r.a) / r.max}%` }} /><b>{r.fmt(r.a)}</b></p>
          <p><i className="pb-b" style={{ width: `${(100 * r.b) / r.max}%` }} /><b>{r.fmt(r.b)}</b></p>
        </div>
      ))}
    </div>
  );
}
