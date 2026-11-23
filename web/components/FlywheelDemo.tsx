// Charts and diagrams of the flywheel walk-through (/flywheel/). Hand-drawn SVG, no chart
// library (Design 07). They only place numbers read from the exported data: a scale maps a
// value to a position, nothing here derives a statistic.
/* eslint-disable @typescript-eslint/no-explicit-any */
import { Flywheel } from "./Flywheel";
import { Icon } from "./Icon";
import { pct } from "@/lib/format";

export function PrototypeLoop({ issuers, turns }: { issuers: number; turns: number }) {
  return (
    <Flywheel id="fw-proto" label="Prototype loop: Knowledge Engine, Signal Forge, Agent Studio, Systematic Credit, Outcomes, then back to the Knowledge Engine"
      stages={[
        { icon: "book", title: "Knowledge Engine", sub: "Know", k: "knowledge", href: "#know" },
        { icon: "activity", title: "Signal Forge", sub: "Signal", k: "signals", href: "#signal" },
        { icon: "bot", title: "Agent Studio", sub: "Explore", k: "studio", href: "#explore" },
        { icon: "briefcase", title: "Systematic Credit", sub: "Invest", k: "credit", href: "#invest" },
        { icon: "refresh", title: "Outcomes", sub: "Learn", k: "learn", href: "#learn" },
      ]}
      arcs={["facts with dates", "forecasts for any signal", "approved signals, scored", "decisions with reasons", "outcomes, a year later"]}
      hub={<><span className="fw-hub-ico"><Icon name="database" size={20} /></span><b>Simulated Market</b>
        <span>{issuers} issuers, one turn per quarter, {turns} turns</span></>} />
  );
}

// World: share downgraded within a year, by fifth of a field's 4-quarter change.
export function CauseBars({ w }: { w: any }) {
  const W = 520, H = 250, L = 44, R = 12, T = 18, B = 46;
  const real: number[] = w.rate[w.factor], fake: number[] = w.rate[w.decoy];
  const top = 0.1, y = (v: number) => T + (1 - v / top) * (H - T - B);
  const slot = (W - L - R) / real.length, bw = slot * 0.3;
  const names = ["Lowest fifth", "2nd", "3rd", "4th", "Highest fifth"];
  return (
    <div className="chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Share of issuers downgraded within a year, by fifth of the change in a field: the real cause against a decoy">
        {[0, 0.05, 0.1].map((t) => (
          <g key={t}><line className="grid-line" x1={L} x2={W - R} y1={y(t)} y2={y(t)} />
            <text className="axis-text" x={L - 6} y={y(t) + 4} textAnchor="end">{pct(t)}</text></g>
        ))}
        {real.map((v, i) => {
          const x0 = L + i * slot + slot / 2;
          return (
            <g key={i}>
              <rect x={x0 - bw - 1} y={y(v)} width={bw} height={y(0) - y(v)} rx={3} fill="var(--c-credit)" />
              <rect x={x0 + 1} y={y(fake[i])} width={bw} height={y(0) - y(fake[i])} rx={3} fill="var(--muted)" opacity={0.55} />
              <text className="axis-text" x={x0 - bw / 2 - 1} y={y(v) - 5} textAnchor="middle">{pct(v, 1)}</text>
              <text className="axis-text" x={x0} y={H - B + 16} textAnchor="middle">{names[i]}</text>
            </g>
          );
        })}
        <text className="axis-text" x={L} y={H - 6}>Issuers sorted each quarter by the change over the last four quarters</text>
      </svg>
      <div className="legend"><span><i style={{ background: "var(--c-credit)" }} />Net leverage: the real cause</span>
        <span><i style={{ background: "var(--muted)", opacity: 0.55 }} />A decoy field</span></div>
    </div>
  );
}

// Know: what a decision on day t may read. A diagram, not data.
export function KnownByT() {
  const rows: [string, string][] = [
    ["Financial reports", "published 45 days after the quarter ends"],
    ["Rating actions", "known the day they happen"],
    ["Outcomes of past decisions", "known a year after each decision"],
  ];
  const W = 520, H = 196, L = 8, X = 340, rh = 44, T = 34;
  return (
    <div className="chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="A decision on day t reads only records published by day t">
        <rect x={X} y={T - 8} width={W - X - 4} height={rows.length * rh + 4} rx={8} fill="var(--sunk)" />
        <text className="axis-text" x={X + (W - X) / 2} y={T + rows.length * rh / 2 - 6} textAnchor="middle">not published yet:</text>
        <text className="axis-text" x={X + (W - X) / 2} y={T + rows.length * rh / 2 + 10} textAnchor="middle">no stage can read it</text>
        {rows.map(([h, d], i) => (
          <g key={h}>
            <rect x={L} y={T + i * rh} width={X - L - 10} height={rh - 10} rx={8} fill="var(--surface)" stroke="var(--c-knowledge)" strokeWidth={1.5} />
            <text x={L + 12} y={T + i * rh + 15} fill="var(--ink)" fontSize={12.5} fontWeight={600}>{h}</text>
            <text className="axis-text" x={L + 12} y={T + i * rh + 29}>{d}</text>
          </g>
        ))}
        <line x1={X} x2={X} y1={12} y2={H - 22} stroke="var(--ink)" strokeWidth={2} />
        <text x={X} y={H - 6} textAnchor="middle" fill="var(--ink)" fontSize={12} fontWeight={600}>decision day t</text>
        <text className="axis-text" x={L} y={16}>Readable on day t</text>
      </svg>
    </div>
  );
}

// Explore: every candidate's p-value on a log axis; the pass line and the one that passed.
export function CandidateStrip({ rows, pPass }: { rows: any[]; pPass: number }) {
  const W = 520, L = 150, R = 16, T = 26, rh = 13, H = T + rows.length * rh + 26;
  const lo = 0.001, x = (p: number) => L + (Math.log10(Math.max(p, lo) / lo) / Math.log10(1 / lo)) * (W - L - R);
  return (
    <div className="chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${rows.length} candidate signals and how often luck alone would do as well; ${rows.filter((r) => r.passed).length} passed`}>
        {[0.001, 0.01, 0.1, 1].map((t) => (
          <g key={t}><line className="grid-line" x1={x(t)} x2={x(t)} y1={T - 4} y2={H - 22} />
            <text className="axis-text" x={x(t)} y={H - 8} textAnchor="middle">{pct(t, t < 0.01 ? 1 : 0)}</text></g>
        ))}
        <line x1={x(pPass)} x2={x(pPass)} y1={T - 4} y2={H - 22} stroke="var(--good)" strokeWidth={1.5} strokeDasharray="4 3" />
        <text x={x(pPass) - 5} y={T - 10} textAnchor="end" fill="var(--good)" fontSize={11} fontWeight={600}>needed to pass: left of this line</text>
        {rows.map((r, i) => {
          const cy = T + i * rh + rh / 2, name = r.label ?? `${r.planted ? "net leverage" : r.field.replace("field_", "decoy ")} · ${r.transform}`;
          return (
            <g key={i}>
              <title>{`${name}: ${pct(r.p_value, 1)} raw, ${pct(r.p_adjusted, 1)} after correcting for ${rows.length} tries`}</title>
              <text className="row-text" x={L - 10} y={cy + 4} textAnchor="end" fontWeight={r.passed ? 700 : 400} fill={r.passed ? "var(--good)" : undefined}>{name}</text>
              <line x1={x(1)} x2={x(r.p_value)} y1={cy} y2={cy} stroke={r.passed ? "var(--good)" : "var(--line)"} strokeWidth={r.passed ? 3 : 2} />
              <circle cx={x(r.p_value)} cy={cy} r={r.passed ? 5 : 3.5} fill={r.passed ? "var(--good)" : "var(--muted)"} stroke="var(--surface)" strokeWidth={1.5} />
            </g>
          );
        })}
      </svg>
      <p className="small muted" style={{ margin: 0 }}>How often luck alone would give a result at least this good (log scale). Further left is stronger evidence. Left of the line is necessary, not sufficient: the bar tightens with the number of candidates tried.</p>
    </div>
  );
}

const bandName = (b: any) => (b.lo === 0 ? `below ${pct(b.hi)}` : b.hi >= 1 ? `above ${pct(b.lo)}` : `${pct(b.lo)} to ${pct(b.hi)}`);

// Signal: of the issuers given a score in each band, the share downgraded within a year.
export function ScoreBands({ s }: { s: any }) {
  const W = 520, H = 250, L = 44, R = 12, T = 22, B = 46, top = 0.4;
  const y = (v: number) => T + (1 - v / top) * (H - T - B);
  const slot = (W - L - R) / s.bands.length, bw = slot * 0.5;
  return (
    <div className="chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Share of issuers downgraded within a year, by the probability the signal gave them">
        {[0, 0.1, 0.2, 0.3, 0.4].map((t) => (
          <g key={t}><line className="grid-line" x1={L} x2={W - R} y1={y(t)} y2={y(t)} />
            <text className="axis-text" x={L - 6} y={y(t) + 4} textAnchor="end">{pct(t)}</text></g>
        ))}
        {s.bands.map((b: any, i: number) => {
          const x0 = L + i * slot + slot / 2;
          return (
            <g key={i}>
              <rect x={x0 - bw / 2} y={y(b.rate)} width={bw} height={y(0) - y(b.rate)} rx={3} fill="var(--c-signals)" />
              <text x={x0} y={y(b.rate) - 6} textAnchor="middle" fill="var(--ink)" fontSize={12} fontWeight={600}>{pct(b.rate, 1)}</text>
              <text className="axis-text" x={x0} y={H - B + 16} textAnchor="middle">{bandName(b)}</text>
              <text className="axis-text" x={x0} y={H - B + 30} textAnchor="middle">{b.n.toLocaleString("en-US")} scores</text>
            </g>
          );
        })}
        <line x1={L} x2={W - R} y1={y(s.base_rate)} y2={y(s.base_rate)} stroke="var(--ink-2)" strokeDasharray="4 3" />
        <text className="axis-text" x={L} y={H - 4}>Probability of a downgrade the signal gave the issuer</text>
      </svg>
      <p className="small muted" style={{ margin: 0 }}>Dashed line: all issuers, {pct(s.base_rate)}.</p>
    </div>
  );
}

// Signal Forge: one quarterly update as written and with its name and date masked, and the
// tone the word list gives each.
export function TextSample({ f }: { f: any }) {
  const t = f.text, same = f.masked_tone_gap === 0;
  return (
    <div className="chart">
      <p className="small muted" style={{ margin: "0 0 6px" }}>The most unfavourable update of this market at the first turn, as written and as it is read with the issuer and the date masked:</p>
      <p className="mono small" style={{ margin: "0 0 4px" }}>{t.as_written}</p>
      <p className="mono small muted" style={{ margin: "0 0 6px" }}>{t.masked}</p>
      <p className="small muted" style={{ margin: 0 }}>Tone {t.tone.toFixed(2)} as written, {t.tone_masked.toFixed(2)} masked, on a scale from −1 (all favourable) to 1 (all unfavourable).
        {same ? ` None of this market's ${f.texts.toLocaleString("en-US")} updates changes its tone when masked.` : " Masking changes the tone of at least one update."}</p>
    </div>
  );
}

// Invest: the two thresholds on the edge axis (a score's probability minus the average rate its
// fit measured), and the share of scores in each zone.
export function TradeZones({ d }: { d: any }) {
  const W = 520, H = 150, L = 10, R = 10, lo = -0.05, top = 0.15, y0 = 44, h = 46;
  const x = (e: number) => L + ((Math.min(Math.max(e, lo), top) - lo) / (top - lo)) * (W - L - R);
  const pts = (e: number) => (e === 0 ? "0" : `+${(e * 100).toFixed(0)} points`);
  const z = d.signal.zones;
  const zones: [number, number, string, string, string][] = [
    [lo, d.exit_edge, "var(--sunk)", "Not held", pct(z.restore)],
    [d.exit_edge, d.enter_edge, "var(--warn-bg)", "No trade", pct(z.hold)],
    [d.enter_edge, top, "var(--c-credit)", "Underweight", pct(z.underweight)],
  ];
  return (
    <div className="chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="What Systematic Credit does at each excess of the downgrade probability over the average rate">
        {zones.map(([a, e, fill, label, share], i) => (
          <g key={label}>
            <rect x={x(a)} y={y0} width={x(e) - x(a)} height={h} fill={fill} rx={i === 0 || i === 2 ? 6 : 0} />
            <text x={(x(a) + x(e)) / 2} y={y0 + 20} textAnchor="middle" fontSize={12.5} fontWeight={700} fill={i === 2 ? "var(--accent-ink)" : "var(--ink)"}>{label}</text>
            <text x={(x(a) + x(e)) / 2} y={y0 + 36} textAnchor="middle" fontSize={11} fill={i === 2 ? "var(--accent-ink)" : "var(--ink-2)"}>{share} of scores</text>
          </g>
        ))}
        {[d.exit_edge, d.enter_edge].map((t, i) => (
          <g key={i}><line x1={x(t)} x2={x(t)} y1={y0 - 14} y2={y0 + h + 8} stroke="var(--ink)" strokeWidth={2} />
            <text x={x(t)} y={y0 - 20} textAnchor="middle" fill="var(--ink)" fontSize={12} fontWeight={700}>{pts(t)}</text>
            <text className="axis-text" x={i ? x(t) + 6 : x(t) - 6} y={y0 + h + 22} textAnchor={i ? "start" : "end"}>{i ? "break-even of a round trip" : "the average rate"}</text></g>
        ))}
        <text className="axis-text" x={L} y={H - 4}>cut at {(lo * 100).toFixed(0)} points · probability minus the average rate →</text>
        <text className="axis-text" x={W - R} y={H - 4} textAnchor="end">cut at +{(top * 100).toFixed(0)} points</text>
      </svg>
    </div>
  );
}

// Learn: cumulative active return after costs, with the cause holding and with it stopped.
export function ReturnPaths({ live, stopped }: { live: any; stopped: any }) {
  const W = 520, H = 250, L = 46, R = 96, T = 16, B = 30, n = live.net.length;
  const lo = -0.004, hi = 0.012;
  const x = (i: number) => L + (i / (n - 1)) * (W - L - R), y = (v: number) => T + (1 - (v - lo) / (hi - lo)) * (H - T - B);
  const d = (v: number[]) => v.map((val, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(val).toFixed(1)}`).join("");
  const k = stopped.stop_turn ? stopped.stop_turn - 1 : null;
  return (
    <div className="chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Cumulative active return after costs over the run: the cause holds, and the cause stops">
        {[-0.004, 0, 0.004, 0.008, 0.012].map((t) => (
          <g key={t}><line className="grid-line" x1={L} x2={W - R} y1={y(t)} y2={y(t)} strokeWidth={t === 0 ? 2 : undefined} />
            <text className="axis-text" x={L - 6} y={y(t) + 4} textAnchor="end">{pct(t, 1)}</text></g>
        ))}
        <path d={d(live.net)} fill="none" stroke="var(--good)" strokeWidth={2.5} strokeLinejoin="round" />
        <path d={d(stopped.net)} fill="none" stroke="var(--bad)" strokeWidth={2.5} strokeLinejoin="round" />
        <circle cx={x(n - 1)} cy={y(live.net[n - 1])} r={4} fill="var(--good)" />
        <circle cx={x(n - 1)} cy={y(stopped.net[n - 1])} r={4} fill="var(--bad)" />
        <text x={x(n - 1) + 8} y={y(live.net[n - 1]) + 4} fill="var(--good)" fontSize={12} fontWeight={700}>{pct(live.net[n - 1], 2)}</text>
        <text className="axis-text" x={x(n - 1) + 8} y={y(live.net[n - 1]) + 18}>cause holds</text>
        <text x={x(n - 1) + 8} y={y(stopped.net[n - 1]) + 4} fill="var(--bad)" fontSize={12} fontWeight={700}>{pct(stopped.net[n - 1], 2)}</text>
        <text className="axis-text" x={x(n - 1) + 8} y={y(stopped.net[n - 1]) + 18}>cause stops</text>
        {k !== null && (
          <g><circle cx={x(k)} cy={y(stopped.net[k])} r={5} fill="var(--surface)" stroke="var(--bad)" strokeWidth={2.5} />
            <text x={x(k) + 2} y={y(stopped.net[k]) + 20} fill="var(--ink)" fontSize={12} fontWeight={600}>first signal withdrawn, turn {stopped.stop_turn}</text></g>
        )}
        <text className="axis-text" x={L} y={H - 6}>{live.dates[0].slice(0, 4)}</text>
        <text className="axis-text" x={x(n - 1)} y={H - 6} textAnchor="end">{live.dates[n - 1].slice(0, 4)}</text>
      </svg>
    </div>
  );
}

// The workflow inside one stage: its steps in order, left to right (top to bottom on a phone).
// A diagram, not data: `tag` says when a step runs or where its result goes.
export type FlowStep = { h: string; d: string; tag?: string };
export function StageFlow({ name, steps }: { name: string; steps: FlowStep[] }) {
  return (
    <div className="stage-flow">
      <span className="label">{name}: the {steps.length} steps inside</span>
      <ol className="sflow" aria-label={`The steps inside ${name}, in order`}>
        {steps.map((s, i) => (
          <li key={s.h}>
            <span className="sflow-head"><span className="fw-n">{i + 1}</span><b>{s.h}</b></span>
            <span className="sflow-d">{s.d}</span>
            {s.tag && <span className="sflow-tag">{s.tag}</span>}
          </li>
        ))}
      </ol>
    </div>
  );
}
