"use client";

import { useEffect, useRef, useState } from "react";
import type { GraphEdge, GraphNode } from "./api";
import { edgeKind, nodeKind, palette } from "./kinds";
import { FRESH_MS, ms } from "./time";
import { NEVER, faint, label, tokens, type CanvasProps } from "./GraphCanvas";

// What the 3D drawing holds. The force engine adds x, y, z to an entity and replaces a fact's
// source and target ids with the entities themselves once it has read them.
type N = { id: string; name: string; kind: string; hue: string; val: number; known: number; x?: number; y?: number; z?: number };
type L = {
  id: string; source: string | N; target: string | N; label: string; kind: string; hue: string;
  known: number; endKnown: number; invalid: boolean; curve: number;
};
type FG = import("3d-force-graph").ForceGraph3DInstance;
const end = (v: string | N) => (typeof v === "string" ? v : v.id);
// Off-focus marks are see-through, so the lit neighbourhood is not hidden behind grey spheres.
const fade = (hex: string, a: number) => {
  const m = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(hex);
  return m ? `rgba(${[1, 2, 3].map((i) => parseInt(m[i], 16)).join(",")},${a})` : hex;
};

/**
 * The same graph drawn in three dimensions with 3d-force-graph (three.js), loaded only when the
 * reader asks for it. It reads the same props as the 2D drawing, so the date, the legend, a
 * search and a selection carry over. What it gives up: fact labels are shown on hover only, and
 * the layout is its own (d3-force in 3D), so an entity is not where it was in 2D.
 */
export function GraphCanvas3D(p: CanvasProps) {
  const box = useRef<HTMLDivElement>(null);
  const fg = useRef<FG | null>(null);
  const state = useRef(p);
  state.current = p;
  const hover = useRef<string | null>(null);
  const nearby = useRef<Set<string> | null>(null);
  const ink = useRef(tokens(null));
  const hue = useRef<Record<string, string>>({});
  const held = useRef<{ nodes: Map<string, N>; links: Map<string, L> }>({ nodes: new Map(), links: new Map() });
  const fitted = useRef(false);
  const [failed, setFailed] = useState(false); // no WebGL context: say so instead of a blank box

  const shown = (known: number) => state.current.at === null || known <= state.current.at;

  // Recompute the lit neighbourhood after a hover or a selection.
  function ring() {
    const { focus, focusEdge } = state.current, center = hover.current ?? focus;
    const { links } = held.current;
    if (center && held.current.nodes.has(center)) {
      const near = new Set([center]);
      for (const l of links.values()) {
        const a = end(l.source), b = end(l.target);
        if (a === center) near.add(b);
        if (b === center) near.add(a);
      }
      nearby.current = near;
    } else if (focusEdge && links.has(focusEdge)) {
      const l = links.get(focusEdge)!;
      nearby.current = new Set([end(l.source), end(l.target)]);
    } else nearby.current = null;
  }

  // While the timeline plays: the entities in the newest facts, found once per paint.
  const newest = useRef<Set<string>>(new Set());
  function nodeColor(n: N): string {
    const { highlight } = state.current, c = ink.current;
    if (newest.current.has(n.id)) return hue.current[n.hue];
    if (nearby.current) return nearby.current.has(n.id) ? hue.current[n.hue] : fade(c.border, 0.15);
    if (!highlight.size) return hue.current[n.hue];
    for (const id of highlight) {
      const l = held.current.links.get(id);
      if (l && (end(l.source) === n.id || end(l.target) === n.id)) return hue.current[n.hue];
    }
    return fade(c.border, 0.15);
  }

  // A fact's colour and width, by the same rules as the 2D drawing.
  function linkLook(l: L): { color: string; width: number } {
    const { highlight, at, fresh, focusEdge, focus } = state.current, c = ink.current;
    const tint = hue.current[l.hue];
    const ended = at === null ? l.invalid : l.endKnown <= at;
    const isNew = fresh && at !== null && l.known > at - FRESH_MS;
    const base = ended ? { color: faint(tint, c.bg), width: 0.3 } : isNew ? { color: c.accent, width: 1.6 } : { color: tint, width: 0.6 };
    const a = end(l.source), b = end(l.target);
    if (focusEdge && !hover.current)
      return l.id === focusEdge ? { color: c.accent, width: 2 } : nearby.current?.has(a) || nearby.current?.has(b) ? base : { color: fade(c.border, 0.12), width: 0.2 };
    const center = hover.current ?? focus;
    if (center) return a === center || b === center ? { ...base, width: base.width + 0.8 } : { color: fade(c.border, 0.12), width: 0.2 };
    if (!highlight.size) return base;
    return highlight.has(l.id) ? { color: c.accent, width: 1.6 } : { color: fade(c.border, 0.12), width: 0.2 };
  }

  // Re-set the accessors so the drawing re-reads the state (3d-force-graph redraws on a set).
  function paint() {
    const g = fg.current;
    if (!g) return;
    const { hidden, at, fresh } = state.current;
    const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
    newest.current = new Set();
    if (fresh && at !== null)
      for (const l of held.current.links.values())
        if (l.known <= at && l.known > at - FRESH_MS) newest.current.add(end(l.source)).add(end(l.target));
    // A fact shows only with both its entities, as in 2D (the library filters the two apart).
    const on = (n?: N) => !!n && !hidden.has(n.kind) && shown(n.known);
    const node = (v: string | N) => (typeof v === "string" ? held.current.nodes.get(v) : v);
    g.backgroundColor(ink.current.bg)
      .nodeVisibility((n) => on(n as N))
      .linkVisibility((l) => !hidden.has((l as L).kind) && shown((l as L).known) && on(node((l as L).source)) && on(node((l as L).target)))
      .nodeColor((n) => nodeColor(n as N))
      .linkColor((l) => linkLook(l as L).color)
      .linkWidth((l) => linkLook(l as L).width)
      .linkDirectionalArrowColor((l) => linkLook(l as L).color)
      // While the timeline plays, the newest facts carry moving dots from source to target.
      .linkDirectionalParticles((l) => (!calm && fresh && at !== null && (l as L).known > at - FRESH_MS ? 2 : 0));
  }

  // Add what is new in the payload; keep what is held, so the layout does not restart from nothing.
  function merge() {
    const g = fg.current;
    if (!g) return;
    const { nodes, edges } = state.current;
    const { nodes: hn, links: hl } = held.current;
    const big = nodes.length > 200;
    let added = 0;
    for (const n of nodes as GraphNode[]) {
      const val = big ? 1 + Math.sqrt(n.degree) * 0.6 : 1 + Math.sqrt(n.degree);
      const had = hn.get(n.id);
      if (had) { had.val = val; had.name = n.name; continue; }
      const k = nodeKind(n.labels);
      hn.set(n.id, { id: n.id, name: n.name, kind: k.key, hue: k.hue, val, known: 0 });
      added++;
    }
    for (const e of edges as GraphEdge[]) {
      const time = { known: e.known_at ? ms(e.known_at) : 0, endKnown: e.ended_known_at ? ms(e.ended_known_at) : NEVER, invalid: !!e.invalid_at };
      const had = hl.get(e.id);
      if (had) { Object.assign(had, time); continue; }
      if (!hn.has(e.source) || !hn.has(e.target)) continue;
      const k = edgeKind(e.name);
      hl.set(e.id, { id: e.id, source: e.source, target: e.target, label: label(e.name), kind: k.key, hue: k.hue, curve: 0, ...time });
      added++;
    }
    // An entity shows from its first fact on; facts between the same two entities bend apart.
    const first = new Map<string, number>(), pairs = new Map<string, L[]>();
    for (const l of hl.values()) {
      const a = end(l.source), b = end(l.target);
      for (const id of [a, b]) first.set(id, Math.min(first.get(id) ?? NEVER, l.known));
      const key = a < b ? `${a}|${b}` : `${b}|${a}`;
      pairs.set(key, [...(pairs.get(key) ?? []), l]);
    }
    for (const n of hn.values()) n.known = first.get(n.id) ?? 0;
    for (const group of pairs.values())
      group.forEach((l, i) => { l.curve = group.length < 2 ? 0 : 0.15 + 0.15 * Math.floor(i / 2) * (i % 2 ? -1 : 1) + (i % 2 ? -0.15 : 0); });
    if (added) g.graphData({ nodes: [...hn.values()], links: [...hl.values()] });
    ring();
    paint();
  }

  // Create the drawing once.
  useEffect(() => {
    let dead = false;
    let resize: ResizeObserver | null = null;
    (async () => {
      const { default: ForceGraph3D } = await import("3d-force-graph");
      if (dead || !box.current) return;
      ink.current = tokens(box.current);
      hue.current = palette(box.current);
      const el = box.current;
      let made: FG;
      try {
        made = new ForceGraph3D(el, { controlType: "orbit" });
      } catch {
        setFailed(true);
        return;
      }
      const g = made
        .width(el.clientWidth)
        .height(el.clientHeight)
        .showNavInfo(false)
        .nodeId("id")
        .nodeVal("val")
        .nodeRelSize(4)
        .nodeOpacity(0.95)
        .nodeResolution(12)
        .nodeLabel((n) => esc((n as N).name))
        .linkLabel((l) => esc((l as L).label))
        .linkCurvature("curve")
        .linkOpacity(0.7)
        .linkDirectionalArrowLength(3)
        .linkDirectionalArrowRelPos(1)
        .linkDirectionalParticleWidth(1.6)
        .linkDirectionalParticleColor(() => ink.current.accent)
        .cooldownTicks(200)
        .onEngineStop(() => {
          // Once the first layout settles: go to what is selected (the 2D view may have chosen
          // it), or fit the whole graph.
          if (!fitted.current && !fly()) { fitted.current = true; fg.current?.zoomToFit(600, 40); }
        })
        .onNodeClick((n) => state.current.onNode((n as N).id))
        .onLinkClick((l) => state.current.onEdge((l as L).id))
        .onBackgroundClick(() => state.current.onStage())
        .onNodeHover((n) => {
          hover.current = n ? (n as N).id : null;
          el.style.cursor = n ? "pointer" : "";
          ring();
          paint();
        });
      fg.current = g;
      resize = new ResizeObserver(() => { if (box.current) g.width(box.current.clientWidth).height(box.current.clientHeight); });
      resize.observe(el);
      merge();
    })();
    return () => {
      dead = true;
      resize?.disconnect();
      // Free the WebGL context now: toggling 2D/3D would otherwise pile contexts up until the
      // browser's limit, since the renderer's dispose does not release it.
      fg.current?.renderer().forceContextLoss();
      fg.current?._destructor();
      fg.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    merge();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [p.nodes, p.edges]);

  // The site switches theme by an attribute on <html> or by the system setting: repaint then.
  useEffect(() => {
    function repaint() {
      if (!box.current) return;
      ink.current = tokens(box.current);
      hue.current = palette(box.current);
      paint();
    }
    const watch = new MutationObserver(repaint);
    watch.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme", "class"] });
    const media = matchMedia("(prefers-color-scheme: dark)");
    media.addEventListener("change", repaint);
    return () => {
      watch.disconnect();
      media.removeEventListener("change", repaint);
    };
  }, []);

  // Fly to the selected entity or fact: the camera stops a fixed distance out on the line from
  // the centre through it, so the entity is in front with its neighbours around it. Returns false
  // when there is nothing selected or the layout has not placed it yet.
  function fly(): boolean {
    const g = fg.current, { focus, focusEdge } = state.current;
    if (!g) return false;
    const { nodes, links } = held.current;
    let t: { x: number; y: number; z: number } | null = null;
    const pos = (n?: N) => (n && n.x !== undefined ? { x: n.x, y: n.y ?? 0, z: n.z ?? 0 } : null);
    if (focus) t = pos(nodes.get(focus));
    else if (focusEdge && links.has(focusEdge)) {
      const l = links.get(focusEdge)!;
      const a = pos(nodes.get(end(l.source))), b = pos(nodes.get(end(l.target)));
      if (a && b) t = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, z: (a.z + b.z) / 2 };
    }
    if (!t) return false;
    fitted.current = true; // the first settle must not pull the camera away from the selection
    const r = Math.hypot(t.x, t.y, t.z) || 1, d = 220;
    g.cameraPosition({ x: t.x * (1 + d / r), y: t.y * (1 + d / r), z: t.z * (1 + d / r) }, t, 800);
    return true;
  }

  useEffect(() => {
    ring();
    paint();
    fly();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [p.focus, p.focusEdge]);

  useEffect(() => {
    paint();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [p.highlight, p.hidden, p.at, p.fresh]);

  // Zoom moves the camera toward or away from the point it orbits, keeping the direction.
  function zoom(f: number) {
    const g = fg.current;
    if (!g) return;
    const c = g.cameraPosition();
    const o = (g.controls() as { target?: { x: number; y: number; z: number } }).target ?? { x: 0, y: 0, z: 0 };
    g.cameraPosition({ x: o.x + (c.x - o.x) * f, y: o.y + (c.y - o.y) * f, z: o.z + (c.z - o.z) * f }, o, 250);
  }

  return (
    <>
      <div ref={box} className="cx-canvas cx-canvas-3d" aria-label="Knowledge graph in three dimensions" />
      {failed && <p className="cx-empty">This browser could not start a 3D drawing (WebGL). Press 2D to go back.</p>}
      <div className="cx-tools" role="toolbar" aria-label="View">
        <button onClick={p.onFlip} aria-label="Show in two dimensions" title="2D" className="cx-flip">2D</button>
        <button onClick={() => zoom(0.7)} aria-label="Zoom in" title="Zoom in">+</button>
        <button onClick={() => zoom(1 / 0.7)} aria-label="Zoom out" title="Zoom out">−</button>
        <button onClick={() => fg.current?.zoomToFit(500, 40)} aria-label="Fit the whole graph" title="Fit">⤢</button>
        <button
          onClick={() => {
            const stage = box.current?.closest(".cx-work");
            if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
            else stage?.requestFullscreen?.().catch(() => {});
          }}
          aria-label="Full screen" title="Full screen"
        >
          ⛶
        </button>
      </div>
    </>
  );
}

// The hover label is set as HTML by the library: escape entity names and fact labels.
const esc = (s: string) => s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
