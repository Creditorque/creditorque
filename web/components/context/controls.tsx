"use client";

// The page's controls: the passcode gate, the drawer's graph and text forms, the search and
// find boxes, the totals strip, the legend and the timeline.

import { useEffect, useMemo, useState, type RefObject } from "react";
import type { Day, GraphEdge, GraphNode } from "./api";
import { legend, type Hue } from "./kinds";
import { SHAPES } from "./shapes";
import { DAY_MS, dayOf, ms, short, weeks } from "./time";

export const MAX_TEXT = 8000;

/** A small "i" that shows a plain explanation on hover or keyboard focus (and on tap, which focuses it). */
export function Tip({ text }: { text: string }) {
  return (
    <span className="cx-tip" tabIndex={0} role="note" aria-label={text}>
      i<span className="cx-tip-box" aria-hidden>{text}</span>
    </span>
  );
}

/** A kind as a tag in its own colour: what an entity or a fact is. */
export function KindTag({ hue, line, children }: { hue: string; line?: boolean; children: React.ReactNode }) {
  return <span className="cx-kind" style={{ ["--k" as string]: `var(--cx-${hue})` }}><Swatch hue={hue} line={line} />{children}</span>;
}

// How entities are named in the simulated market, so a code such as C12 can be read.
const CODES: [string, string, string][] = [
  ["company", "C12", "a company that issues bonds"],
  ["debt", "C77 6.25% 2031", "a bond: issuer, coupon, maturity"],
  ["rating", "R1", "a rating agency"],
  ["firm", "F3", "a bank, investor or adviser"],
  ["person", "P4", "a person, such as a chief executive"],
];

/** The key to entity names: each code prefix as a tag in its type's colour. */
export function NameKey() {
  return (
    <div className="cx-key">
      <span className="cx-kicker">Names are codes<Tip text="The market is simulated, so entities have short code names instead of real ones. The letter says the type." /></span>
      <ul>{CODES.map(([hue, code, what]) => (
        <li key={code}><KindTag hue={hue}><b>{code}</b></KindTag><span>{what}</span></li>
      ))}</ul>
    </div>
  );
}

/** An entity type's shape in its colour, or a fact group's line. */
export function Swatch({ hue, line }: { hue: string; line?: boolean }) {
  if (line) return <span className="cx-swatch cx-swatch-line" style={{ background: `var(--cx-${hue})` }} aria-hidden />;
  const s = SHAPES[hue as Hue] ?? SHAPES.other;
  return (
    <svg className="cx-shape" viewBox="0 0 100 100" aria-hidden>
      <path d={s.path} fill={`var(--cx-${hue})`} />
    </svg>
  );
}

/** The passcode, asked for only before something is added; reading needs none. */
export function Gate({ onUnlock }: { onUnlock: (value: string) => Promise<string> }) {
  const [value, setValue] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  return (
    <form
      className="cx-card"
      onSubmit={async (e) => {
        e.preventDefault();
        setBusy(true);
        setError(await onUnlock(value));
        setBusy(false);
      }}
    >
      <h2>Passcode</h2>
      <p className="cx-note">
        Anyone may read and search these graphs. Adding a text costs model calls, so creating a graph or adding a text
        needs the passcode. It is kept in this tab until you lock it or close the tab.
      </p>
      <div className="cx-row">
        <input
          className="cx-input" type="password" autoComplete="current-password" aria-label="Passcode" autoFocus
          value={value} onChange={(e) => setValue(e.target.value)}
        />
        <button className="cx-btn" disabled={busy || !value}>{busy ? "Checking" : "Continue"}</button>
      </div>
      {error && <p className="cx-error" role="alert">{error}</p>}
    </form>
  );
}

export function NewGraph({ taken, onCreate }: { taken: string[]; onCreate: (g: string) => Promise<void> | void }) {
  const [name, setName] = useState("");
  const exists = taken.includes(name);
  const valid = /^[a-z0-9][a-z0-9_-]{0,47}$/.test(name) && !exists;
  return (
    <form className="cx-card" onSubmit={(e) => { e.preventDefault(); if (valid) { onCreate(name); setName(""); } }}>
      <h2>New graph</h2>
      <p className="cx-note">
        An empty graph of its own. Texts added to one graph never touch another. Use lower-case letters, digits, hyphens
        and underscores, starting with a letter or digit.
      </p>
      <div className="cx-row">
        <input
          className="cx-input" placeholder="e.g. energy-issuers" value={name} aria-label="New graph name" maxLength={48} autoFocus
          onChange={(e) => setName(e.target.value.toLowerCase().replace(/[^a-z0-9_-]/g, "-"))}
        />
        <button className="cx-btn" disabled={!valid}>Create</button>
      </div>
      {exists && <p className="cx-error">A graph named {name} already exists.</p>}
    </form>
  );
}

export function AddText(p: { graph: string; disabled: boolean; error: string; onAdd: (text: string, title: string, published: string) => Promise<boolean> }) {
  const [text, setText] = useState("");
  const [title, setTitle] = useState("");
  const [published, setPublished] = useState("");
  const [since, setSince] = useState<number | null>(null); // when the pending add started
  const [now, setNow] = useState(0);
  useEffect(() => {
    if (since === null) return;
    const t = setInterval(() => setNow(Date.now()), 500);
    return () => clearInterval(t);
  }, [since]);
  const seconds = since === null ? 0 : Math.max(0, Math.floor((now - since) / 1000));
  return (
    <form
      className="cx-card"
      aria-busy={since !== null}
      onSubmit={async (e) => {
        e.preventDefault();
        const start = Date.now();
        setSince(start);
        setNow(start);
        try {
          if (await p.onAdd(text, title, published)) { setText(""); setTitle(""); }
        } finally {
          setSince(null);
        }
      }}
    >
      <h2>Add a text to <span className="cx-mono">{p.graph}</span></h2>
      <label className="cx-field">
        <span>Title</span>
        <input className="cx-input" value={title} maxLength={200} onChange={(e) => setTitle(e.target.value)} placeholder="Where it came from" />
      </label>
      <label className="cx-field">
        <span>Published</span>
        <input className="cx-input" type="datetime-local" value={published} onChange={(e) => setPublished(e.target.value)} />
        <small>When it became public. Empty means now.</small>
      </label>
      <label className="cx-field">
        <span>Text</span>
        <textarea className="cx-input cx-text" value={text} maxLength={MAX_TEXT} onChange={(e) => setText(e.target.value)} placeholder="Paste a news item, an event or a note about an issuer or a bond." />
        <small>{text.length.toLocaleString()} of {MAX_TEXT.toLocaleString()} characters</small>
      </label>
      <button className="cx-btn cx-btn-wait" disabled={p.disabled || !text.trim()}>
        {since !== null ? <><span className="cx-spinner" aria-hidden />Reading the text… {seconds} s</> : "Add to graph"}
      </button>
      {since !== null && (
        <p className="cx-meta" role="status">
          Claude is finding the entities and facts, then the graph is updated. This usually takes 5 to 15 seconds.
        </p>
      )}
      {p.error && <p className="cx-error" role="alert">{p.error}</p>}
    </form>
  );
}

/** Goes to an entity by name, among those drawn. */
export function FindBox({ nodes, onFind }: { nodes: GraphNode[]; onFind: (id: string) => void }) {
  const [q, setQ] = useState("");
  const [miss, setMiss] = useState(false);
  const names = useMemo(() => [...nodes].sort((a, b) => b.degree - a.degree).map((n) => n.name), [nodes]);
  return (
    <form
      className="cx-field cx-find"
      onSubmit={(e) => {
        e.preventDefault();
        const k = q.trim().toLowerCase();
        const n = nodes.find((x) => x.name.toLowerCase() === k) ?? nodes.find((x) => x.name.toLowerCase().startsWith(k));
        setMiss(!n);
        if (n) onFind(n.id);
      }}
    >
      <span>Find entity<Tip text="Jump to one entity by its code name, such as C12. Covers the whole graph, not only what is drawn." /></span>
      <input className="cx-input" list="cx-names" value={q} placeholder="C12, P40, R1" onChange={(e) => { setQ(e.target.value); setMiss(false); }} aria-invalid={miss} />
      <datalist id="cx-names">{names.slice(0, 2000).map((n) => <option key={n} value={n} />)}</datalist>
    </form>
  );
}

/** Hybrid search over facts; with an entity selected, it can rank the facts near it first. */
export function SearchBox({ disabled, near: nearName, input, onSearch }: { disabled: boolean; near: string | null; input: RefObject<HTMLInputElement | null>; onSearch: (q: string, near: boolean) => void }) {
  const [q, setQ] = useState("");
  const [near, setNear] = useState(true);
  return (
    <form className="cx-field cx-search" onSubmit={(e) => { e.preventDefault(); onSearch(q, near && !!nearName); }}>
      <span>Ask the graph <kbd className="cx-kbd">/</kbd><Tip text="Ask in plain words. It returns the facts that match best, by meaning and by the words used, each with its source text. Press / to jump here." /></span>
      <div className="cx-row">
        <input ref={input} className="cx-input" value={q} maxLength={500} onChange={(e) => setQ(e.target.value)} placeholder="why was the issuer downgraded?" aria-label="Search the facts" />
        {nearName && (
          <button type="button" className="cx-chip" aria-pressed={near} onClick={() => setNear((v) => !v)} title="Rank the facts nearest this entity first">
            near {nearName}
          </button>
        )}
        <button className="cx-btn" disabled={disabled || !q.trim()}>Search</button>
        {q && <button type="button" className="cx-link" onClick={() => { setQ(""); onSearch("", false); }}>Clear</button>}
      </div>
    </form>
  );
}

/** The totals as of the date shown, and how much of it is drawn. */
export function Kpis(p: { totals: { texts: number; entities: number; facts: number; ended: number }; shown: { nodes: number; edges: number }; label: string }) {
  const cells: [string, number, string][] = [
    ["Texts", p.totals.texts, "Dated news items and notices read so far. Every fact keeps the texts it came from."],
    ["Entities", p.totals.entities, "The things the texts name: companies, bonds, rating agencies, banks and investors, people."],
    ["Facts", p.totals.facts, "Statements that link two entities, such as \u201cR2 downgraded C67\u201d, each with the day it became known."],
    ["Ended facts", p.totals.ended, "Facts a later text contradicted. They are kept with an end date, not erased, so the past stays readable."],
  ];
  return (
    <dl className="cx-kpis">
      {cells.map(([k, v, title]) => (
        <div key={k}>
          <dt>{k}<Tip text={title} /></dt>
          <dd>{v.toLocaleString()}</dd>
        </div>
      ))}
      <div className="cx-kpi-wide">
        <dt>Known as of<Tip text="The graph as it stood on this day: only texts published by then. Move the timeline below the graph to go back in time." /></dt>
        <dd>{p.label}</dd>
        <small>{p.shown.nodes.toLocaleString()} entities and {p.shown.edges.toLocaleString()} facts drawn</small>
      </div>
    </dl>
  );
}

/** What the colours mean, with how many of each are drawn; a click hides or shows that kind. */
// What each kind is, shown on hover over its legend row.
const ABOUT: Record<string, string> = {
  "node:Company": "Issuers and operating companies",
  "node:DebtInstrument": "Bonds, loans and other debt",
  "node:RatingAgency": "Credit rating agencies",
  "node:FinancialFirm": "Banks, funds, investors and advisers",
  "node:Person": "Executives, directors and other people",
  "node:other": "Anything else the text names",
  "edge:rating": "Ratings, outlooks, upgrades and downgrades",
  "edge:debt": "Issuing, lending, covenants, exchanges, defaults",
  "edge:firm": "Ownership, investments, deals and trades",
  "edge:person": "Roles, appointments and departures",
  "edge:company": "Customers, suppliers and contracts",
  "edge:other": "Any other relation",
};

/**
 * The key to the drawing, and its filter. Entities read by shape and colour, facts by line
 * colour. A click hides or shows a kind; "only" shows one kind alone in its group; "show all"
 * undoes every filter. The last line explains the marks that are not kinds (ended, new,
 * selected) and how to move the drawing.
 */
export function Legend(p: {
  nodes: GraphNode[]; edges: GraphEdge[]; ended: boolean; hidden: Set<string>; three: boolean; playing: boolean;
  onToggle: (key: string) => void; onSolo: (key: string) => void; onAll: () => void;
}) {
  const l = useMemo(() => legend(p.nodes.map((n) => n.labels), p.edges.map((e) => e.name)), [p.nodes, p.edges]);
  const group = (title: string, how: string, rows: typeof l.nodes, line: boolean) => {
    return (
      <div className="cx-legend-group">
        <p className="cx-kicker">{title}<span className="cx-legend-how">{how}</span><Tip text={title === "Entities" ? "Each dot is an entity; its shape and colour give its type. Click a type to hide or show it." : "Each line is a fact; its colour says what the fact is about, matching the entity type it is most about. Click a group to hide or show it."} /></p>
        <ul>
          {rows.map((k) => {
            const off = p.hidden.has(k.key);
            return (
              <li key={k.key} className="cx-legend-row">
                <button className="cx-legend-item" aria-pressed={!off} onClick={() => p.onToggle(k.key)}
                  title={`${ABOUT[k.key] ?? k.label}. Click to ${off ? "show" : "hide"}.`}>
                  <Swatch hue={k.hue} line={line} />
                  {k.label} <span className="cx-legend-n">{k.n.toLocaleString()}</span>
                </button>
                {rows.length > 1 && (
                  <button className="cx-legend-only" onClick={() => p.onSolo(k.key)} aria-label={`Show only ${k.label}`}>only</button>
                )}
              </li>
            );
          })}
        </ul>
      </div>
    );
  };
  return (
    <div className="cx-legend" aria-label="Legend">
      {group("Entities", "shape and colour", l.nodes, false)}
      {group("Facts", "line colour", l.edges, true)}
      <div className="cx-legend-keys">
        {p.ended && <span><span className="cx-swatch cx-swatch-line cx-swatch-faint" aria-hidden />ended by a later text</span>}
        {p.playing && <span><span className="cx-swatch cx-swatch-line cx-swatch-new" aria-hidden />first known in the last 10 days</span>}
        {p.three && <span><span className="cx-swatch cx-swatch-ring" aria-hidden />selected</span>}
        <span className="cx-legend-tip">{p.three ? "Drag to turn, scroll to zoom." : "Drag to move, scroll to zoom."} Click an entity or a line for its details.</span>
        {p.hidden.size > 0 && <button className="cx-link" onClick={p.onAll}>Show all ({p.hidden.size} hidden)</button>}
      </div>
    </div>
  );
}

/**
 * Texts per week, with a cursor for the date the graph is shown as of. Dragging moves the date;
 * play steps a week at a time from the first text to the last.
 */
export function Timeline(p: { days: Day[]; at: string; playing: boolean; onAt: (day: string) => void; onPlay: () => void }) {
  const bars = useMemo(() => weeks(p.days), [p.days]);
  if (!p.days.length) return null;
  const first = ms(`${p.days[0].day}T00:00:00Z`);
  const last = ms(`${p.days[p.days.length - 1].day}T00:00:00Z`);
  const span = Math.max(1, Math.round((last - first) / DAY_MS));
  const index = p.at ? Math.min(span, Math.max(0, Math.round((ms(`${p.at}T00:00:00Z`) - first) / DAY_MS))) : span;
  const cursor = ms(`${dayOf(first + index * DAY_MS)}T23:59:59Z`);
  const top = Math.max(1, ...bars.map((b) => b.texts));
  const x = (t: number) => ((t - first) / (last + DAY_MS - first)) * 100;
  const months: { at: number; name: string }[] = [];
  for (let d = new Date(first); d.getTime() <= last; d = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 1)))
    if (d.getUTCDate() === 1 || d.getTime() === first)
      months.push({ at: d.getTime(), name: d.toLocaleDateString(undefined, { month: "short", timeZone: "UTC" }) });
  const step = (weeksBy: number) => {
    const next = Math.min(span, Math.max(0, index + 7 * weeksBy));
    p.onAt(next >= span ? "" : dayOf(first + next * DAY_MS));
  };
  return (
    <div className="cx-timeline">
      <div className="cx-timeline-head">
        <button className="cx-btn cx-btn-icon" onClick={p.onPlay} aria-label={p.playing ? "Pause" : "Play the year"}>
          {p.playing ? "❚❚" : "▶"}
        </button>
        <button className="cx-btn cx-btn-quiet cx-btn-icon" onClick={() => step(-1)} aria-label="A week earlier" disabled={index === 0}>‹</button>
        <button className="cx-btn cx-btn-quiet cx-btn-icon" onClick={() => step(1)} aria-label="A week later" disabled={!p.at}>›</button>
        <p className="cx-timeline-date">
          <strong>{p.at ? short(`${p.at}T12:00:00Z`) : "Latest"}</strong>
          <span className="cx-meta">{p.at ? "Only what was published by the end of this day" : `Everything, through ${short(`${p.days[p.days.length - 1].day}T12:00:00Z`)}`}</span>
        </p>
        {p.at && <button className="cx-link" onClick={() => p.onAt("")}>Back to latest</button>}
      </div>
      <div className="cx-timeline-track">
        <svg viewBox="0 0 100 40" preserveAspectRatio="none" aria-hidden>
          {bars.map((b) => {
            const left = x(b.start), w = Math.max(0.2, x(b.start + 7 * DAY_MS) - left - 0.25);
            const h = Math.sqrt(b.texts / top) * 38; // square root: one busy week does not flatten the rest
            return <rect key={b.start} x={left} y={40 - h} width={w} height={h} className={b.start <= cursor ? "cx-bar-on" : "cx-bar-off"} />;
          })}
          <line x1={x(cursor)} x2={x(cursor)} y1={0} y2={40} className="cx-cursor" />
        </svg>
        <input
          type="range" min={0} max={span} value={index} aria-label="Known as of"
          aria-valuetext={p.at ? short(`${p.at}T12:00:00Z`) : "latest"}
          onChange={(e) => { const i = Number(e.target.value); p.onAt(i >= span ? "" : dayOf(first + i * DAY_MS)); }}
        />
        <div className="cx-months" aria-hidden>
          {months.map((m) => <span key={m.at} style={{ left: `${x(m.at)}%` }}>{m.name}</span>)}
        </div>
      </div>
    </div>
  );
}
