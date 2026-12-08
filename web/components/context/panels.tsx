"use client";

// The inspector beside the graph: one entity's profile (overview, timeline, sources), one fact
// with where it came from and what replaced it, one text with what it produced, the search
// results, or, with nothing selected, the most connected entities. Everything is as of `at`.

import { useMemo, useState } from "react";
import type { GraphEdge, GraphNode, Source, TextView } from "./api";
import { KindTag, Swatch, Tip } from "./controls";
import { edgeKind, nodeKind } from "./kinds";
import { ended, known, ms, short } from "./time";

export type Ctx = {
  byId: Map<string, GraphNode>;
  edges: GraphEdge[]; // every fact drawn, known or not by `at`
  at: number | null;
  summaries: boolean; // false when viewed before the latest text: later texts rewrite summaries
  onNode: (id: string) => void;
  onEdge: (id: string) => void;
  onText: (id: string) => void;
};

const sentence = (name: string) => name.toLowerCase().replaceAll("_", " ");
const latestFirst = (a: GraphEdge, b: GraphEdge) => ms(b.known_at ?? "") - ms(a.known_at ?? "");

function Name({ id, c }: { id: string; c: Ctx }) {
  const n = c.byId.get(id);
  return <button className="cx-ref" onClick={() => c.onNode(id)}>{n?.name ?? "?"}</button>;
}

function Status({ e, c }: { e: GraphEdge; c: Ctx }) {
  return ended(e, c.at)
    ? <span className="cx-tag cx-tag-ended" title="A later text contradicted this fact; it is kept with its end date">Ended</span>
    : <span className="cx-tag" title="No later text has contradicted this fact">Live</span>;
}

/** The fact that took this one's place: same two entities and name, stated by the ending text. */
function replacement(e: GraphEdge, c: Ctx): GraphEdge | undefined {
  const by = e.ended_by?.id;
  if (!by) return undefined;
  const stated = c.edges.filter((x) => x.id !== e.id && x.sources.some((s) => s.id === by) && known(x, c.at));
  return (
    stated.find((x) => x.name === e.name && x.source === e.source && x.target === e.target) ??
    stated.find((x) => x.name === e.name && (x.target === e.target || x.source === e.source))
  );
}

function FactRow({ e, c, date = true }: { e: GraphEdge; c: Ctx; date?: boolean }) {
  const k = edgeKind(e.name);
  const gone = ended(e, c.at);
  const next = gone ? replacement(e, c) : undefined;
  return (
    <li className={gone ? "cx-fact cx-fact-ended" : "cx-fact"}>
      {date && e.known_at && <time className="cx-fact-date">{short(e.known_at)}</time>}
      <button className="cx-fact-text" onClick={() => c.onEdge(e.id)}>
        <Swatch hue={k.hue} line />
        {e.fact}
      </button>
      {gone && e.ended_by && (
        <span className="cx-fact-end">
          Ended {short(e.ended_by.available_at)} by{" "}
          <button className="cx-ref" onClick={() => c.onText(e.ended_by!.id)}>{e.ended_by.title}</button>
          {next && <>; now: <button className="cx-ref" onClick={() => c.onEdge(next.id)}>{next.fact}</button></>}
        </span>
      )}
    </li>
  );
}

function SourceList({ sources, c }: { sources: Source[]; c: Ctx }) {
  return (
    <ol className="cx-texts">
      {sources.map((s) => (
        <li key={s.id}>
          <time>{short(s.available_at)}</time>
          <button className="cx-ref" onClick={() => c.onText(s.id)}>{s.title}</button>
        </li>
      ))}
    </ol>
  );
}

export function EntityPanel({ node, c }: { node: GraphNode; c: Ctx }) {
  const [tab, setTab] = useState<"overview" | "timeline" | "sources">("overview");
  const facts = useMemo(
    () => c.edges.filter((e) => (e.source === node.id || e.target === node.id) && known(e, c.at)).sort(latestFirst),
    [c.edges, c.at, node.id],
  );
  const live = facts.filter((e) => !ended(e, c.at));
  const sources = useMemo(() => {
    const m = new Map<string, Source>();
    facts.forEach((e) => e.sources.forEach((s) => { if (c.at === null || ms(s.available_at) <= c.at) m.set(s.id, s); }));
    return [...m.values()].sort((a, b) => ms(b.available_at) - ms(a.available_at));
  }, [facts, c.at]);
  const groups = useMemo(() => {
    const m = new Map<string, { hue: string; facts: GraphEdge[] }>();
    live.forEach((e) => {
      const k = edgeKind(e.name);
      if (!m.has(k.label)) m.set(k.label, { hue: k.hue, facts: [] });
      m.get(k.label)!.facts.push(e);
    });
    return [...m.entries()];
  }, [live]);
  const kind = nodeKind(node.labels);
  const first = facts.length ? facts[facts.length - 1].known_at : null;
  return (
    <>
      <p className="cx-kicker">Entity <KindTag hue={kind.hue}>{kind.label}</KindTag></p>
      <h2>{node.name}</h2>
      {!facts.length ? (
        <p className="cx-meta">Not yet named in any text published by this date.</p>
      ) : (
        <>
          <dl className="cx-stats">
            <div><dt>Live facts</dt><dd>{live.length}</dd></div>
            <div><dt>Ended</dt><dd>{facts.length - live.length}</dd></div>
            <div><dt>Texts</dt><dd>{sources.length}</dd></div>
            <div><dt>First seen</dt><dd>{first ? short(first) : "?"}</dd></div>
          </dl>
          <div className="cx-tabs" role="tablist">
            {(["overview", "timeline", "sources"] as const).map((t) => (
              <button key={t} role="tab" aria-selected={tab === t} onClick={() => setTab(t)}>
                {t === "overview" ? "Overview" : t === "timeline" ? `Timeline (${facts.length})` : `Sources (${sources.length})`}
              </button>
            ))}
          </div>
          {tab === "overview" && (
            <div className="cx-tabpanel">
              {c.summaries ? node.summary && <p className="cx-summary">{node.summary}</p> : (
                <p className="cx-meta">The summary is hidden before the latest text: later texts rewrite it.</p>
              )}
              {groups.map(([label, g]) => (
                <section key={label} className="cx-group">
                  <h3><Swatch hue={g.hue} line />{label}</h3>
                  <ul className="cx-facts">{g.facts.slice(0, 8).map((e) => <FactRow key={e.id} e={e} c={c} date={false} />)}</ul>
                  {g.facts.length > 8 && <p className="cx-meta">and {g.facts.length - 8} more in the timeline</p>}
                </section>
              ))}
            </div>
          )}
          {tab === "timeline" && (
            <ul className="cx-facts cx-tabpanel">{facts.map((e) => <FactRow key={e.id} e={e} c={c} />)}</ul>
          )}
          {tab === "sources" && <div className="cx-tabpanel"><SourceList sources={sources} c={c} /></div>}
        </>
      )}
    </>
  );
}

export function FactPanel({ edge: e, c }: { edge: GraphEdge; c: Ctx }) {
  const k = edgeKind(e.name);
  const gone = ended(e, c.at);
  const next = gone ? replacement(e, c) : undefined;
  const sources = e.sources.filter((s) => c.at === null || ms(s.available_at) <= c.at);
  return (
    <>
      <p className="cx-kicker">Fact <KindTag hue={k.hue} line>{k.label}</KindTag> {sentence(e.name)}</p>
      <h2>{e.fact}</h2>
      <p className="cx-path"><Name id={e.source} c={c} /> <span aria-hidden>→</span> <Name id={e.target} c={c} /> <Status e={e} c={c} /></p>
      <dl className="cx-stats">
        {e.known_at && <div><dt>Known since<Tip text="The day the first text stating this fact was published: when the market could first know it." /></dt><dd>{short(e.known_at)}</dd></div>}
        {e.valid_at && <div><dt>True from<Tip text="The day the fact became true in the world, as the text says. It can be earlier than the day it became known." /></dt><dd>{short(e.valid_at)}</dd></div>}
        {gone && e.invalid_at && <div><dt>True until<Tip text="The day a later text says the fact stopped being true. The fact is kept, marked ended." /></dt><dd>{short(e.invalid_at)}</dd></div>}
      </dl>
      {gone && e.ended_by && (
        <section className="cx-group">
          <h3>Replaced</h3>
          <p>
            Ended by <button className="cx-ref" onClick={() => c.onText(e.ended_by!.id)}>{e.ended_by.title}</button>, published {short(e.ended_by.available_at)}.
          </p>
          {next && <ul className="cx-facts"><FactRow e={next} c={c} /></ul>}
        </section>
      )}
      <section className="cx-group">
        <h3>Stated in {sources.length === 1 ? "1 text" : `${sources.length} texts`}</h3>
        <SourceList sources={sources} c={c} />
      </section>
    </>
  );
}

/** One text, with the names it mentions marked, and the facts it states. */
export function TextPanel({ view, c }: { view: TextView; c: Ctx }) {
  const parts = useMemo(() => {
    const names = view.entities.map((n) => n.name).filter(Boolean).sort((a, b) => b.length - a.length);
    if (!names.length) return [view.text.content];
    const esc = names.map((n) => n.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
    return view.text.content.split(new RegExp(`(${esc.join("|")})`, "g"));
  }, [view]);
  const byName = new Map(view.entities.map((n) => [n.name, n]));
  return (
    <>
      <p className="cx-kicker">Text · published {short(view.text.available_at)}</p>
      <h2>{view.text.title}</h2>
      <blockquote className="cx-quote">
        {parts.map((s, i) => {
          const n = byName.get(s);
          return n ? <mark key={i}><button className="cx-ref" onClick={() => c.onNode(n.id)}>{s}</button></mark> : <span key={i}>{s}</span>;
        })}
      </blockquote>
      <p className="cx-meta">{view.text.source}</p>
      <section className="cx-group">
        <h3>Named {view.entities.length === 1 ? "1 entity" : `${view.entities.length} entities`}</h3>
        <p className="cx-chips">
          {view.entities.map((n) => (
            <button key={n.id} className="cx-chip" onClick={() => c.onNode(n.id)}><Swatch hue={nodeKind(n.labels).hue} />{n.name}</button>
          ))}
        </p>
      </section>
      <section className="cx-group">
        <h3>Stated {view.edges.length === 1 ? "1 fact" : `${view.edges.length} facts`}, lit on the graph</h3>
        <ul className="cx-facts">{view.edges.map((e) => <FactRow key={e.id} e={e} c={c} date={false} />)}</ul>
      </section>
    </>
  );
}

export function HitsPanel({ query, near, hits, c }: { query: string; near: string | null; hits: GraphEdge[]; c: Ctx }) {
  return (
    <>
      <p className="cx-kicker">Search · words and meaning{near ? ` · nearest ${near} first` : ""}</p>
      <h2>{hits.length ? `${hits.length} facts for “${query}”` : `No facts for “${query}”`}</h2>
      <ol className="cx-hits">
        {hits.map((e) => (
          <li key={e.id}>
            <button className="cx-hit" onClick={() => c.onEdge(e.id)}>
              <span>{e.fact}</span>
              <span className="cx-meta">
                {c.byId.get(e.source)?.name} → {c.byId.get(e.target)?.name}
                {e.known_at && ` · ${short(e.known_at)}`}
                {ended(e, c.at) && " · ended"}
              </span>
            </button>
          </li>
        ))}
      </ol>
    </>
  );
}

/** With nothing selected: the most connected entities as of the date, and how to read the page. */
export function OverviewPanel({ nodes, c }: { nodes: GraphNode[]; c: Ctx }) {
  const top = useMemo(() => {
    const degree = new Map<string, number>();
    c.edges.forEach((e) => {
      if (!known(e, c.at) || ended(e, c.at)) return;
      degree.set(e.source, (degree.get(e.source) ?? 0) + 1);
      degree.set(e.target, (degree.get(e.target) ?? 0) + 1);
    });
    return nodes
      .filter((n) => degree.has(n.id))
      .map((n) => ({ n, d: degree.get(n.id)! }))
      .sort((a, b) => b.d - a.d)
      .slice(0, 12);
  }, [nodes, c.edges, c.at]);
  const recent = useMemo(() => {
    const m = new Map<string, Source>();
    c.edges.forEach((e) => e.sources.forEach((s) => { if (c.at === null || ms(s.available_at) <= c.at) m.set(s.id, s); }));
    return [...m.values()].sort((a, b) => ms(b.available_at) - ms(a.available_at)).slice(0, 6);
  }, [c.edges, c.at]);
  return (
    <>
      <p className="cx-kicker">Overview</p>
      {recent.length > 0 && (
        <section className="cx-tabpanel">
          <h3>Latest texts{c.at !== null ? " by this date" : ""}</h3>
          <SourceList sources={recent} c={c} />
        </section>
      )}
      <section className="cx-group">
        <h3>Most connected{c.at !== null ? " by this date" : ""}<Tip text="The entities with the most facts that still hold. A live fact is one no later text has contradicted." /></h3>
        <ol className="cx-rank">
          {top.map(({ n, d }) => (
            <li key={n.id}>
              <button className="cx-ref" onClick={() => c.onNode(n.id)}><Swatch hue={nodeKind(n.labels).hue} />{n.name}</button>
              <span className="cx-legend-n">{d} live facts</span>
            </li>
          ))}
        </ol>
      </section>
      <section className="cx-group cx-help">
        <h3>Reading the graph</h3>
        <ul>
          <li>Click an entity for its profile: what holds now, its history, the texts behind it.</li>
          <li>Click a fact for its source texts and, if it ended, the text that ended it and what replaced it.</li>
          <li>Drag the timeline, or press play, to see the graph as it was known on each date.</li>
          <li>Search by meaning; with an entity selected, facts near it rank first.</li>
        </ul>
      </section>
    </>
  );
}
