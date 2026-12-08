"use client";
import Link from "next/link";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ApiError, client, type Added, type Client, type Day, type GraphEdge, type GraphNode, type Payload, type TextView } from "./api";
import { AddText, FindBox, Gate, Kpis, Legend, NameKey, NewGraph, SearchBox, Timeline, Tip } from "./controls";
import { GraphCanvas, graphKey } from "./GraphCanvas";
import { GraphCanvas3D } from "./GraphCanvas3D";
import { EntityPanel, FactPanel, HitsPanel, OverviewPanel, TextPanel, type Ctx } from "./panels";
import { DAY_MS, dayOf, endOfDay, ended, known, ms, short, totalsAt } from "./time";
import { legend } from "./kinds";

const KEY = "context-layer-passcode"; // kept for this tab only; it is needed only to add
const SIZES = [100, 300, 1000, 3000]; // how many of the best-connected entities to draw
const STEP_MS = 650; // one week of the timeline per step while it plays

function readKey() {
  try {
    return sessionStorage.getItem(KEY) ?? "";
  } catch {
    return "";
  }
}

function saveKey(v: string) {
  try {
    if (v) sessionStorage.setItem(KEY, v);
    else sessionStorage.removeItem(KEY);
  } catch {
    /* private window: the passcode is asked again next time */
  }
}

type Selected = { kind: "node"; id: string } | { kind: "edge"; id: string } | { kind: "text"; view: TextView } | null;
type Drawer = "" | "unlock" | "text" | "graph";
const TITLE = { text: "Add a text", graph: "New graph" } as const;
type Hits = { query: string; near: string | null; center: string | null; ids: string[] };

/**
 * The whole graph is loaded once (the best-connected entities and their facts, each with when it
 * became known and when it ended); the date is a filter on the page, so the timeline can move
 * and play without reloading or moving anything. Search and a text's view ask the backend as of
 * the date, so nothing published later can reach them.
 */
export function ContextLab({ api }: { api: string }) {
  // Anyone may read and search; the passcode is asked for only to create a graph or add a text.
  const reader = useMemo(() => client(api, ""), [api]);
  const [code, setCode] = useState(""); // the accepted passcode, or "" while read-only
  const writer: Client | null = useMemo(() => (code ? client(api, code) : null), [api, code]);
  const [graphs, setGraphs] = useState<string[]>([]);
  const [graph, setGraph] = useState("");
  const [at, setAt] = useState(""); // a day (YYYY-MM-DD), or "" for everything known now
  const [playing, setPlaying] = useState(false);
  const [days, setDays] = useState<Day[]>([]);
  const [limit, setLimit] = useState(300);
  const [nodes, setNodes] = useState<GraphNode[]>([]);
  const [edges, setEdges] = useState<GraphEdge[]>([]);
  const [hits, setHits] = useState<Hits | null>(null);
  const [selected, setSelected] = useState<Selected>(null);
  // What was open before, most recent last, so the inspector can step back through it.
  const [trail, setTrail] = useState<Exclude<Selected, null>[]>([]);
  const [drawer, setDrawer] = useState<Drawer>(""); // which drawer is open
  const [after, setAfter] = useState<"text" | "graph">("text"); // where the passcode leads
  const [busy, setBusy] = useState<string>("");
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const [addError, setAddError] = useState("");
  const [hidden, setHidden] = useState<Set<string>>(new Set());
  const [three, setThree] = useState(false); // the 3D drawing instead of the 2D one
  const search = useRef<HTMLInputElement>(null);
  const toggle = (key: string) =>
    setHidden((h) => {
      const next = new Set(h);
      if (!next.delete(key)) next.add(key);
      return next;
    });
  // Show one kind alone within its group (entities or facts); the other group is left as it is.
  // The group is every kind in the loaded graph, not only those known by the date shown, so a
  // kind that first appears later stays hidden while the timeline moves.
  const solo = (key: string) => {
    const all = legend(nodes.map((n) => n.labels), edges.map((e) => e.name));
    const group = (key.startsWith("node:") ? all.nodes : all.edges).map((k) => k.key);
    setHidden((h) => new Set([...[...h].filter((k) => !group.includes(k)), ...group.filter((k) => k !== key)]));
  };

  const fail = useCallback((e: unknown) => {
    if (e instanceof ApiError && e.status === 401) {
      saveKey("");
      setCode("");
      setDrawer((d) => (d ? "unlock" : d)); // an open drawer asks for the passcode again
      setError("The passcode was not accepted.");
    } else setError(e instanceof Error ? e.message : String(e));
  }, []);

  // The graphs, for everyone; and a passcode kept for this tab, if it is still accepted.
  useEffect(() => {
    let dead = false;
    reader
      .graphs()
      .then(({ graphs }) => {
        if (dead) return;
        setGraphs(graphs);
        setGraph((g) => g || graphs[0] || "");
      })
      .catch((e) => !dead && fail(e));
    const saved = readKey();
    if (saved)
      client(api, saved)
        .unlock()
        .then(() => !dead && setCode(saved))
        .catch(() => saveKey(""));
    return () => {
      dead = true;
    };
  }, [api, reader, fail]);

  // Adding needs the passcode: ask for it first, then open what was asked for.
  const open = (want: "text" | "graph") => {
    setAddError("");
    if (code) return setDrawer(want);
    setAfter(want);
    setDrawer("unlock");
  };
  async function unlock(value: string): Promise<string> {
    try {
      await client(api, value).unlock();
      saveKey(value);
      setCode(value);
      setDrawer(after);
      return "";
    } catch (e) {
      return e instanceof ApiError && e.status === 401 ? "That passcode was not accepted." : e instanceof Error ? e.message : String(e);
    }
  }

  const merge = useCallback((p: Payload) => {
    setNodes((old) => {
      const m = new Map(old.map((n) => [n.id, n]));
      p.nodes.forEach((n) => m.set(n.id, { ...m.get(n.id), ...n, summary: n.summary || m.get(n.id)?.summary || "" }));
      return [...m.values()];
    });
    setEdges((old) => {
      const m = new Map(old.map((e) => [e.id, e]));
      p.edges.forEach((e) => { if (!p.dated || !m.has(e.id)) m.set(e.id, e); }); // a dated copy never replaces the full one
      return [...m.values()];
    });
  }, []);

  // The chosen graph, whole, with its timeline; an ingest redraws in place (see `add`).
  const Canvas = three ? GraphCanvas3D : GraphCanvas;
  const want = graphKey(graph, limit);
  const [loaded, setLoaded] = useState("");
  useEffect(() => {
    if (!graph) return;
    let dead = false;
    Promise.all([reader.view(graph, limit, ""), reader.timeline(graph)])
      .then(([v, t]) => {
        if (dead) return;
        setNodes(v.nodes);
        setEdges(v.edges);
        setDays(t.days);
        setLoaded(want);
      })
      .catch((e) => !dead && fail(e));
    return () => {
      dead = true;
    };
  }, [reader, graph, limit, want, fail]);
  const loading = !!graph && loaded !== want;

  // Play: a week per step from the first text (or the date shown) to the last, then the latest.
  const atRef = useRef(at);
  useEffect(() => {
    atRef.current = at;
  }, [at]);
  useEffect(() => {
    if (!playing || !days.length) return;
    const last = days[days.length - 1].day;
    const t = setInterval(() => {
      const next = dayOf(ms(`${atRef.current || days[0].day}T00:00:00Z`) + 7 * DAY_MS);
      if (next >= last) {
        setPlaying(false);
        setAt("");
      } else setAt(next);
    }, STEP_MS);
    return () => clearInterval(t);
  }, [playing, days]);
  function play() {
    if (playing) return setPlaying(false);
    if (!at && days.length) setAt(days[0].day);
    setHits(null);
    setPlaying(true);
  }

  const atMs = at ? endOfDay(at) : null;
  const latest = days.length ? endOfDay(days[days.length - 1].day) : null;
  const byId = useMemo(() => new Map(nodes.map((n) => [n.id, n])), [nodes]);
  const edgeById = useMemo(() => new Map(edges.map((e) => [e.id, e])), [edges]);
  const shown = useMemo(() => {
    const e = edges.filter((x) => known(x, atMs));
    const ids = new Set(e.flatMap((x) => [x.source, x.target]));
    return { nodes: nodes.filter((n) => ids.has(n.id)), edges: e };
  }, [nodes, edges, atMs]);
  const highlight = useMemo(
    () => new Set(selected?.kind === "text" ? selected.view.edges.map((e) => e.id) : (hits?.ids ?? [])),
    [hits, selected],
  );

  // A new graph or size starts a new drawing, with nothing selected or highlighted.
  function reset() {
    setHits(null);
    setSelected(null);
    setTrail([]);
    setPlaying(false);
  }
  const pickGraph = (g: string) => { reset(); setAt(""); setGraph(g); };
  const pickSize = (n: number) => { reset(); setLimit(n); };
  const pickDate = (d: string) => { setPlaying(false); setAt(d); };

  // Open an entity, a fact or a text, keeping what was open on the trail.
  function go(next: Exclude<Selected, null>) {
    if (selected && !same(selected, next)) setTrail((t) => [...t.slice(-49), selected]);
    setSelected(next);
  }
  function back() {
    const prev = trail[trail.length - 1];
    if (!prev) return;
    setTrail((t) => t.slice(0, -1));
    setSelected(prev);
    if (prev.kind === "node") reader.neighbors(graph, prev.id, "").then(merge, fail);
  }

  async function openNode(id: string) {
    go({ kind: "node", id });
    try {
      merge(await reader.neighbors(graph, id, "")); // the whole neighbourhood; the date filters it here
    } catch (e) {
      fail(e);
    }
  }

  async function openText(id: string) {
    try {
      const view = await reader.text(graph, id, at);
      merge(view);
      go({ kind: "text", view });
    } catch (e) {
      fail(e);
    }
  }

  async function create(name: string): Promise<boolean> {
    if (!writer) return false;
    setError("");
    try {
      setAfter("graph");
      await writer.create(name);
      const { graphs } = await reader.graphs();
      setGraphs(graphs);
      pickGraph(name);
      return true;
    } catch (e) {
      fail(e);
      return false;
    }
  }

  async function add(text: string, title: string, published: string): Promise<boolean> {
    if (!writer || !graph) return false;
    setBusy("Reading the text and adding it to the graph");
    setError("");
    setAddError("");
    setNote("");
    try {
      const when = published ? new Date(published).toISOString() : null;
      setAfter("text");
      const out: Added = await writer.ingest(graph, text, title, when);
      const n = (k: number, one: string, many: string) => `${k} ${k === 1 ? one : many}`;
      setNote(`Added ${n(out.entities.length, "entity", "entities")} and ${n(out.facts.length, "fact", "facts")}.`);
      reset();
      setAt("");
      setDrawer("");
      // Redraw in place: the fresh view, plus the new text's own entities and facts (which may be
      // too thinly linked to rank among the best-connected), shown lit with the text open.
      // A failure here is not a failure to add: the text is in the graph.
      try {
        const [v, t, x] = await Promise.all([reader.view(graph, limit, ""), reader.timeline(graph), reader.text(graph, out.episode, "")]);
        setNodes(v.nodes);
        setEdges(v.edges);
        setDays(t.days);
        merge(x);
        setSelected({ kind: "text", view: x });
      } catch (e) {
        fail(e);
      }
      return true;
    } catch (e) {
      if (e instanceof ApiError && e.status !== 401) setAddError(`Not added: ${e.message}`);
      else fail(e);
      return false;
    } finally {
      setBusy("");
    }
  }

  // The entity a search can centre on: the one selected, else the centre of the results shown.
  const nearId = selected?.kind === "node" ? selected.id : (hits?.center ?? null);

  async function ask(q: string, nearOn: boolean) {
    if (!graph) return;
    if (!q.trim()) return setHits(null);
    const center = nearOn ? nearId : null;
    setBusy("Searching");
    setError("");
    try {
      const p = await reader.search(graph, q, at, center);
      merge(p);
      setTrail([]);
      setHits({ query: q, near: center ? (byId.get(center)?.name ?? null) : null, center, ids: p.edges.map((e) => e.id) });
      setSelected(null);
    } catch (e) {
      fail(e);
    } finally {
      setBusy("");
    }
  }

  // Keys: "/" goes to the search box; Escape steps back (selection, then results, then the drawer).
  useEffect(() => {
    function key(e: KeyboardEvent) {
      const typing = e.target instanceof HTMLElement && /INPUT|TEXTAREA|SELECT/.test(e.target.tagName);
      if (e.key === "/" && !typing) {
        e.preventDefault();
        search.current?.focus();
      } else if (e.key === "Escape") {
        if (drawer) setDrawer("");
        else if (selected) { setSelected(null); setTrail([]); }
        else setHits(null);
      }
    }
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [drawer, selected]);

  const ctx: Ctx = {
    byId, edges, at: atMs, summaries: atMs === null || (latest !== null && atMs >= latest),
    onNode: openNode,
    onEdge: (id) => go({ kind: "edge", id }),
    onText: openText,
  };
  const node = selected?.kind === "node" ? byId.get(selected.id) : undefined;
  const edge = selected?.kind === "edge" ? edgeById.get(selected.id) : undefined;
  const trailName = (s: Exclude<Selected, null>) =>
    s.kind === "node" ? (byId.get(s.id)?.name ?? "entity")
      : s.kind === "edge" ? "fact"
      : `text${s.view.text.title ? ` "${clip(s.view.text.title)}"` : ""}`;
  const hitEdges = hits ? hits.ids.map((id) => edgeById.get(id)).filter((e): e is GraphEdge => !!e) : [];
  const totals = totalsAt(days, atMs);

  return (
    <div className="cx-app">
      <header className="cx-head">
        <div>
          <p className="cx-kicker">Live · prototype</p>
          <h1>Context Engine</h1>
          <p className="cx-lede">
            The Context Engine reads dated texts, such as news and filings, and keeps what they say as a graph: who is
            linked to whom, and since when. Move the timeline to see only what was known on a given day; a fact a later
            text contradicts is ended, not erased. This one runs on a simulated year of bond-market news.{" "}
            <Link href="/capabilities/knowledge/">How it works and what was tested →</Link>
          </p>
        </div>
        <div className="cx-head-actions">
          <label className="cx-field">
            <span>Graph<Tip text="Each graph is its own collection of texts. bond-market is the simulated year; New graph starts an empty one." /></span>
            <select className="cx-input" value={graph} onChange={(e) => pickGraph(e.target.value)} aria-label="Graph" disabled={!!busy}>
              {graphs.map((g) => <option key={g}>{g}</option>)}
            </select>
          </label>
          <button className="cx-btn cx-btn-quiet" onClick={() => open("graph")}>New graph</button>
          <button className="cx-btn" onClick={() => open("text")} disabled={!graph}>Add a text</button>
          {code && <button className="cx-link" onClick={() => { saveKey(""); setCode(""); }} title="Forget the passcode in this tab">Lock</button>}
        </div>
      </header>

      {graph && <Kpis totals={totals} shown={{ nodes: shown.nodes.length, edges: shown.edges.length }} label={at ? short(`${at}T12:00:00Z`) : "Latest"} />}

      {graph && graph === "bond-market" && <NameKey />}

      <div className="cx-bar">
        <SearchBox disabled={!graph || !!busy} near={nearId ? (byId.get(nearId)?.name ?? null) : null} input={search} onSearch={ask} />
        <FindBox nodes={shown.nodes} onFind={openNode} />
        <label className="cx-field cx-date">
          <span>Draw<Tip text="Only the most connected entities are drawn, so the picture stays readable. Search and Find still cover the whole graph." /></span>
          <select className="cx-input" value={limit} onChange={(e) => pickSize(Number(e.target.value))} aria-label="How many entities to draw">
            {SIZES.map((n) => <option key={n} value={n}>top {n.toLocaleString()}</option>)}
          </select>
        </label>
      </div>
      {(busy || loading) && <p className="cx-status" role="status"><span className="cx-spinner" aria-hidden />{busy || "Loading the graph"}</p>}
      {note && !busy && <p className="cx-status">{note}</p>}
      {error && <p className="cx-error" role="alert">{error}</p>}
      {graph && !loading && shown.nodes.length > 0 && (
        <Legend nodes={shown.nodes} edges={shown.edges} ended={shown.edges.some((e) => ended(e, atMs))} hidden={hidden} onToggle={toggle} onSolo={solo} onAll={() => setHidden(new Set())} three={three} playing={playing} />
      )}

      <div className="cx-work">
        <div className="cx-stage">
          {graph && !loading && (
            <Canvas
              key={`${loaded}|${three}`}
              nodes={nodes}
              edges={edges}
              at={atMs}
              fresh={playing}
              highlight={highlight}
              hidden={hidden}
              focus={node?.id ?? null}
              focusEdge={edge?.id ?? null}
              onNode={openNode}
              onEdge={(id) => go({ kind: "edge", id })}
              onStage={() => { setSelected(null); setTrail([]); }}
              onFlip={() => setThree((v) => !v)}
            />
          )}
          {busy.startsWith("Reading") && <div className="cx-veil" aria-hidden><span className="cx-spinner cx-spinner-big" />Adding to the graph</div>}
          {graph && !loading && totals.facts === 0 && (
            <p className="cx-empty">{days.length ? "Nothing was published by this date." : "This graph is empty. Press Add a text above to begin."}</p>
          )}
          {!graph && <p className="cx-empty">No graph yet. Press New graph above to make one.</p>}
        </div>

        <aside className="cx-inspector" aria-label="Details">
          {(selected || hits) && (
            <div className="cx-inspector-nav">
              {selected && trail.length > 0 ? (
                <button className="cx-link" onClick={back} title={`Back to ${trailName(trail[trail.length - 1])}`}>
                  ← Back to {trailName(trail[trail.length - 1])}
                </button>
              ) : selected && hits ? <button className="cx-link" onClick={() => { setSelected(null); setTrail([]); }}>← Results</button> : null}
              {(selected || hits) && <button className="cx-link" onClick={() => { if (selected) { setSelected(null); setTrail([]); } else setHits(null); }}>Close</button>}
            </div>
          )}
          {node ? <EntityPanel key={node.id} node={node} c={ctx} />
            : edge ? <FactPanel edge={edge} c={ctx} />
            : selected?.kind === "text" ? <TextPanel view={selected.view} c={ctx} />
            : hits ? <HitsPanel query={hits.query} near={hits.near} hits={hitEdges} c={ctx} />
            : <OverviewPanel nodes={nodes} c={ctx} />}
        </aside>

        <Timeline days={days} at={at} playing={playing} onAt={pickDate} onPlay={play} />
      </div>

      {drawer && (
        <div className="cx-drawer-wrap" onClick={(e) => { if (e.target === e.currentTarget && !busy) setDrawer(""); }}>
          <aside className="cx-drawer" aria-label={TITLE[drawer === "unlock" ? after : drawer]}>
            <div className="cx-drawer-head">
              <p className="cx-kicker">{drawer === "graph" || (drawer === "unlock" && after === "graph") ? "New graph" : `Add a text to ${graph}`}</p>
              <button className="cx-link" onClick={() => setDrawer("")}>Close</button>
            </div>
            {drawer === "unlock" && <Gate onUnlock={unlock} />}
            {drawer === "text" && graph && <AddText graph={graph} disabled={!!busy} onAdd={add} error={addError} />}
            {drawer === "graph" && <NewGraph taken={graphs} onCreate={async (g) => { if (await create(g)) setDrawer("text"); }} />}
          </aside>
        </div>
      )}
    </div>
  );
}

const same = (a: Exclude<Selected, null>, b: Exclude<Selected, null>) =>
  a.kind === b.kind && (a.kind === "text" ? a.view.text.id === (b as typeof a).view.text.id : a.id === (b as typeof a).id);
const clip = (s: string) => (s.length > 28 ? `${s.slice(0, 27)}…` : s);
