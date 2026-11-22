// Hand-drawn SVG charts (no chart library, Design 07). They only place numbers read from the data.
/* eslint-disable @typescript-eslint/no-explicit-any */

export function Sparkline({ ec }: { ec: { dates: string[]; values: number[] } }) {
  const v = ec.values, n = v.length;
  if (!n) return null;
  const W = 640, H = 140, P = 28;
  const lo = Math.min(...v, 1), hi = Math.max(...v, 1);
  const x = (i: number) => P + (n > 1 ? i / (n - 1) : 0) * (W - 2 * P);
  const y = (val: number) => H - P / 2 - ((val - lo) / (hi - lo || 1)) * (H - P);
  const d = v.map((val, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(val).toFixed(1)}`).join("");
  return (
    <div className="chart" style={{ maxWidth: 640 }}>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Net equity curve">
        <line className="grid-line" x1={P} x2={W - P} y1={y(1)} y2={y(1)} />
        <text className="axis-text" x={W - P + 4} y={y(1) + 4}>1.0</text>
        <path d={d} fill="none" stroke="var(--s-net)" strokeWidth={2} />
        <text className="axis-text" x={P} y={H - 2}>{ec.dates[0].slice(0, 7)}</text>
        <text className="axis-text" x={W - P} y={H - 2} textAnchor="end">{ec.dates[n - 1].slice(0, 7)} · {v[n - 1].toFixed(2)}</text>
      </svg>
    </div>
  );
}

export function Dumbbell({ rows }: { rows: any[] }) {
  const W = 760, rowH = 20, L = 210, R = 24, T = 26;
  const vals = rows.flatMap((r) => [r["gross SR"], r["net SR"]]);
  const lo = Math.floor(Math.min(...vals, 0) * 2) / 2, hi = Math.ceil(Math.max(...vals, 0) * 2) / 2;
  const x = (v: number) => L + ((v - lo) / (hi - lo)) * (W - L - R);
  const H = T + rows.length * rowH + 10;
  const ticks: number[] = [];
  for (let t = lo; t <= hi + 1e-9; t += 0.5) ticks.push(t);
  return (
    <>
      <div className="tw chart">
        <svg viewBox={`0 0 ${W} ${H}`} style={{ minWidth: 560 }} role="img" aria-label="Gross and net Sharpe ratio per trial">
          {ticks.map((t) => (
            <g key={t}>
              <line className="grid-line" x1={x(t)} x2={x(t)} y1={T - 6} y2={H - 6} strokeWidth={t === 0 ? 2 : undefined} />
              <text className="axis-text" x={x(t)} y={T - 10} textAnchor="middle">{t.toFixed(1)}</text>
            </g>
          ))}
          {rows.map((r, i) => {
            const y = T + i * rowH + rowH / 2, g = r["gross SR"], n = r["net SR"];
            return (
              <g key={`${r.plan}-${r.trial}`}>
                <title>{`${r.plan} ${r.trial}: gross ${g.toFixed(2)}, net ${n.toFixed(2)}, turnover ${r["turnover/yr"].toFixed(1)}/yr, ${r.verdict}`}</title>
                <rect x={0} y={y - rowH / 2} width={W} height={rowH} fill="transparent" />
                <text className="row-text" x={L - 8} y={y + 4} textAnchor="end">{r.plan} · {r.trial}</text>
                <line x1={x(g)} x2={x(n)} y1={y} y2={y} stroke="var(--muted)" strokeWidth={2} />
                <circle cx={x(g)} cy={y} r={5} fill="var(--s-gross)" stroke="var(--surface)" strokeWidth={2} />
                <circle cx={x(n)} cy={y} r={5} fill="var(--s-net)" stroke="var(--surface)" strokeWidth={2} />
              </g>
            );
          })}
        </svg>
      </div>
      <p className="small muted" style={{ margin: 0 }}>Annualized Sharpe ratio (√12). Hover a row for turnover and verdict.</p>
    </>
  );
}

export function QuintTable({ q }: { q: any[] }) {
  const cols = ["Q1", "Q2", "Q3", "Q4", "Q5", "universe"];
  const max = Math.max(...q.flatMap((r) => cols.map((c) => Math.abs(r[c]))));
  return (
    <div className="tw"><table><tbody>
      <tr><th>Plan</th><th>Score</th>{cols.map((c) => <th key={c} className="num">{c}</th>)}</tr>
      {q.map((r) => (
        <tr key={`${r.plan}-${r.trial}`}><td>{r.plan}</td><td className="mono small">{r.trial}</td>
          {cols.map((c) => (
            <td key={c} className="num">
              <div style={{ display: "flex", alignItems: "center", gap: 6, justifyContent: "flex-end" }}>
                <span>{r[c].toFixed(2)}</span>
                <span style={{ display: "inline-block", height: 8, width: Math.round((Math.abs(r[c]) / max) * 40), background: "var(--s-gross)", borderRadius: "0 4px 4px 0", opacity: 0.7 }} />
              </div>
            </td>
          ))}
        </tr>
      ))}
    </tbody></table></div>
  );
}

const bar = (x0: number, y: number, w: number, h: number) =>
  `M${x0} ${y} h${w - 4} a4 4 0 0 1 4 4 v${h - 8} a4 4 0 0 1 -4 4 h${-(w - 4)} z`;

export function AlertBars({ rows }: { rows: any[] }) {
  const color: Record<string, string> = { event: "var(--s-net)", control: "var(--s-gross)", other: "var(--muted)" };
  const sorted = rows.slice().sort((a, b) => b.falsifier_alerts - a.falsifier_alerts || a.cik - b.cik);
  const W = 760, rowH = 18, L = 170, R = 40, T = 24;
  const max = Math.max(1, ...rows.map((d) => d.falsifier_alerts));
  const x = (v: number) => L + (v / max) * (W - L - R);
  const H = T + sorted.length * rowH + 8;
  const ticks = [...Array(max + 1).keys()].filter((t) => max <= 10 || t % 2 === 0);
  return (
    <>
      <div className="tw chart">
        <svg viewBox={`0 0 ${W} ${H}`} style={{ minWidth: 520 }} role="img" aria-label="Falsifier alerts per issuer in the replay">
          {ticks.map((t) => (
            <g key={t}>
              <line className="grid-line" x1={x(t)} x2={x(t)} y1={T - 4} y2={H - 6} />
              <text className="axis-text" x={x(t)} y={T - 8} textAnchor="middle">{t}</text>
            </g>
          ))}
          {sorted.map((d, i) => {
            const y = T + i * rowH, v = d.falsifier_alerts, w = Math.max(0, x(v) - L);
            return (
              <g key={d.cik}>
                <title>{`CIK ${d.cik} (${d.role}${d.pilot ? ", pilot" : ""}): ${v} falsifier alert(s), ${d.covenant_amendment_facts} covenant amendment fact(s), ${d.amend_sentences_in_window} dated amendment sentence(s) in the window`}</title>
                <rect x={0} y={y} width={W} height={rowH} fill="transparent" />
                <text className="row-text" x={L - 8} y={y + rowH / 2 + 4} textAnchor="end" fontWeight={d.role !== "other" ? 700 : undefined}>
                  {d.role !== "other" ? `${d.role} · ` : ""}{d.cik}
                </text>
                {v > 0 && <path d={bar(L, y + 3, w, rowH - 6)} fill={color[d.role]} />}
                <text className="axis-text" x={x(v) + 6} y={y + rowH / 2 + 4}>{v}</text>
              </g>
            );
          })}
        </svg>
      </div>
      <p className="small muted" style={{ margin: 0 }}>Falsifier alerts per issuer (covenant amendment or default dated within the staleness limit), unmasked replay. Hover a row for the extraction counts behind it.</p>
    </>
  );
}

export function DecileChart({ rates }: { rates: Record<string, number[]> }) {
  const W = 760, H = 280, L = 48, R = 20, T = 16, B = 36;
  const keys = ["ref", "logit", "gbm"];
  const color: Record<string, string> = { ref: "var(--muted)", logit: "var(--s-gross)", gbm: "var(--s-net)" };
  const max = Math.ceil(Math.max(...keys.flatMap((k) => rates[k])) * 10) / 10;
  const x = (i: number) => L + (i + 0.5) * ((W - L - R) / 10);
  const y = (v: number) => T + (1 - v / max) * (H - T - B);
  const yt = [...Array(Math.round(max * 20) + 1).keys()].map((i) => i * 0.05);
  return (
    <div className="tw chart">
      <svg viewBox={`0 0 ${W} ${H}`} style={{ minWidth: 520 }} role="img" aria-label="Observed event rate by score decile for the reference and both models">
        {yt.map((t) => (
          <g key={t}>
            <line className="grid-line" x1={L} x2={W - R} y1={y(t)} y2={y(t)} />
            <text className="axis-text" x={L - 6} y={y(t) + 4} textAnchor="end">{Math.round(t * 100)} %</text>
          </g>
        ))}
        {[...Array(10).keys()].map((i) => <text key={i} className="axis-text" x={x(i)} y={H - B + 18} textAnchor="middle">{i + 1}</text>)}
        <text className="axis-text" x={(L + W - R) / 2} y={H - 4} textAnchor="middle">score decile (1 = lowest predicted)</text>
        {keys.map((k) => <polyline key={k} fill="none" stroke={color[k]} strokeWidth={2} points={rates[k].map((v, i) => `${x(i)},${y(v)}`).join(" ")} />)}
        {keys.map((k) => rates[k].map((v, i) => (
          <g key={`${k}-${i}`}>
            <title>{`${k} · decile ${i + 1}: ${(100 * v).toFixed(1)} % events`}</title>
            <circle cx={x(i)} cy={y(v)} r={10} fill="transparent" />
            <circle cx={x(i)} cy={y(v)} r={4} fill={color[k]} stroke="var(--surface)" strokeWidth={2} />
          </g>
        )))}
      </svg>
    </div>
  );
}

export function ImportanceBars({ groups }: { groups: any[] }) {
  const W = 760, rowH = 22, L = 130, R = 70, T = 8;
  const max = Math.max(...groups.map((d) => d.d_brier));
  const x = (v: number) => L + (Math.max(0, v) / max) * (W - L - R);
  const H = T + groups.length * rowH + 4;
  return (
    <div className="tw chart">
      <svg viewBox={`0 0 ${W} ${H}`} style={{ minWidth: 520 }} role="img" aria-label="Permutation importance by feature group">
        {groups.map((d, i) => {
          const yy = T + i * rowH, w = x(d.d_brier) - L;
          return (
            <g key={d.unit}>
              <title>{`${d.unit}: Brier rises ${d.d_brier.toFixed(6)}; rose in ${d.folds_positive} of ${d.folds} blocks`}</title>
              <rect x={0} y={yy} width={W} height={rowH} fill="transparent" />
              <text className="row-text" x={L - 8} y={yy + rowH / 2 + 4} textAnchor="end">{d.unit.replace("_", " ")}</text>
              {w > 4 && <path d={bar(L, yy + 4, w, rowH - 8)} fill="var(--s-net)" />}
              <text className="axis-text" x={x(d.d_brier) + 6} y={yy + rowH / 2 + 4}>{d.d_brier.toFixed(4)}</text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export function CalTable({ cells }: { cells: any[] }) {
  const sh = [...new Set(cells.map((c) => c.true_sharpe_ann as number))].sort((a, b) => a - b);
  const rows: Record<string, Record<number, number>> = {};
  cells.forEach((c) => ((rows[`${c.generator} · ${c.years} y`] ||= {})[c.true_sharpe_ann] = c.pass_rate));
  return (
    <div className="tw"><table><tbody>
      <tr><th>Returns · length</th>{sh.map((s) => <th key={s} className="num">SR {s.toFixed(1)}</th>)}</tr>
      {Object.entries(rows).map(([k, r]) => (
        <tr key={k}><td>{k}</td>{sh.map((s) => <td key={s} className="num">{r[s] === undefined ? "—" : `${(100 * r[s]).toFixed(1)} %`}</td>)}</tr>
      ))}
    </tbody></table></div>
  );
}

// One count across releases as a step line (it holds its value until the next release).
// Small multiples: one panel per count, each on its own axis from zero.
export function StepPanel({ title, labels, values, note }: { title: string; labels: string[]; values: number[]; note?: string }) {
  const n = values.length;
  if (!n) return null;
  const W = 320, H = 130, L = 10, R = 34, T = 14, B = 24;
  const hi = Math.max(...values, 1);
  const x = (i: number) => L + (n > 1 ? i / (n - 1) : 0) * (W - L - R);
  const y = (v: number) => T + (1 - v / hi) * (H - T - B);
  const d = values.map((v, i) => (i ? `H${x(i).toFixed(1)}V${y(v).toFixed(1)}` : `M${x(0).toFixed(1)},${y(v).toFixed(1)}`)).join("");
  return (
    <div className="card chart" style={{ display: "grid", gap: 6 }}>
      <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
        <b className="small">{title}</b><span className="mono">{values[n - 1].toLocaleString("en-US")}</span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${title} by release: ${values.join(", ")}`}>
        <line className="grid-line" x1={L} x2={W - R} y1={y(0)} y2={y(0)} />
        <line className="grid-line" x1={L} x2={W - R} y1={y(hi)} y2={y(hi)} strokeDasharray="2 3" />
        <text className="axis-text" x={W - R + 4} y={y(hi) + 4}>{hi.toLocaleString("en-US")}</text>
        <text className="axis-text" x={W - R + 4} y={y(0) + 4}>0</text>
        <path d={d} fill="none" stroke="var(--s-net)" strokeWidth={2} />
        {values.map((v, i) => (
          <g key={i}>
            <title>{`${labels[i]}: ${v.toLocaleString("en-US")}`}</title>
            <rect x={x(i) - 12} y={T} width={24} height={H - T - B} fill="transparent" />
            <circle cx={x(i)} cy={y(v)} r={4} fill="var(--s-net)" stroke="var(--surface)" strokeWidth={2} />
          </g>
        ))}
        <text className="axis-text" x={x(0)} y={H - 6}>{labels[0]}</text>
        <text className="axis-text" x={x(n - 1)} y={H - 6} textAnchor="end">{labels[n - 1]}</text>
      </svg>
      {note && <span className="small muted">{note}</span>}
    </div>
  );
}
