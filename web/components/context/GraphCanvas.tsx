"use client";

import { useEffect, useRef } from "react";
import type Sigma from "sigma";
import type { NodeHoverDrawingFunction } from "sigma/rendering";
import type { MultiDirectedGraph } from "graphology";
import type { GraphEdge, GraphNode } from "./api";
import { edgeKind, nodeKind, palette } from "./kinds";
import { shapeImage } from "./shapes";
import { FRESH_MS, ms } from "./time";

export type CanvasProps = {
  nodes: GraphNode[];
  edges: GraphEdge[];
  at: number | null; // the time the graph is shown as of (ms); null: everything known now
  fresh: boolean; // while the timeline plays: facts first known in the last days stand out
  highlight: Set<string>; // fact ids to bring forward (search hits, a text's facts); empty: none
  hidden: Set<string>; // legend keys switched off (kinds.ts), such as "node:Person"
  focus: string | null; // the selected entity: its neighbourhood stays lit and the camera goes to it
  focusEdge: string | null; // the selected fact: its two ends stay lit and the camera goes to it
  onNode: (id: string) => void;
  onEdge: (id: string) => void;
  onStage: () => void;
  onFlip: () => void; // switch between the 2D and the 3D drawing
};

export const label = (name: string) => name.toLowerCase().replaceAll("_", " ");
export const NEVER = Number.POSITIVE_INFINITY;

// Facts between the same two entities bend apart, so their labels do not lie on one line.
function curvature(index: number, max: number, base: number): number {
  if (index < 0) return -curvature(-index, max, base);
  const amplitude = 3.5;
  return ((amplitude * (1 - Math.exp(-max / amplitude)) * base) * index) / max;
}

// A fact a later text ended: drawn faint and thin, its label says so. Faint is the colour mixed
// 30% into the background, opaque: the curved-edge program draws a translucent colour as white.
const rgb = (hex: string) => {
  const m = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(hex);
  return m ? [1, 2, 3].map((i) => parseInt(m[i], 16)) : null;
};
export const faint = (hex: string, bg: string) => {
  const a = rgb(hex), b = rgb(bg);
  if (!a || !b) return hex;
  return `#${a.map((v, i) => Math.round(v * 0.3 + b[i] * 0.7).toString(16).padStart(2, "0")).join("")}`;
};

/** The page's colours, read where the page defines them (its aliases live on `.cx`). */
export function tokens(el: Element | null) {
  const css = getComputedStyle(el ?? document.documentElement);
  const v = (k: string) => css.getPropertyValue(k).trim();
  return { text: v("--c-text"), muted: v("--c-muted"), accent: v("--c-accent"), border: v("--c-border"), surface: v("--c-surface"), bg: v("--c-bg") };
}

/**
 * Sigma.js (WebGL) over a graphology graph that only grows: a new payload adds what is new,
 * places it next to what it touches, and runs a short ForceAtlas2 pass. Time is a filter in the
 * reducers, so moving the date or playing the timeline never moves an entity: a fact shows once
 * its first text is published and turns faint once the text that ended it is.
 */
export function GraphCanvas(p: CanvasProps) {
  const box = useRef<HTMLDivElement>(null);
  const sigma = useRef<Sigma | null>(null);
  const graph = useRef<MultiDirectedGraph | null>(null);
  const state = useRef(p); // what the reducers read; refreshed on every render
  state.current = p;
  const hover = useRef<string | null>(null);
  // Around the active entity or fact: the entities to keep lit, or null when none is active.
  const nearby = useRef<Set<string> | null>(null);
  const ink = useRef({ text: "", muted: "", accent: "", border: "", surface: "", bg: "" });
  const bend = useRef<((g: MultiDirectedGraph) => void) | null>(null);

  // Create Sigma once.
  useEffect(() => {
    let dead = false;
    (async () => {
      const [{ default: SigmaCtor }, { MultiDirectedGraph }, { EdgeArrowProgram }, curve, { createNodeImageProgram }] = await Promise.all([
        import("sigma"),
        import("graphology"),
        import("sigma/rendering"),
        import("@sigma/edge-curve"),
        import("@sigma/node-image"),
      ]);
      if (dead || !box.current) return;
      const c = tokens(box.current);
      ink.current = c;
      const g = new MultiDirectedGraph();
      const shown = (known: number) => {
        const at = state.current.at;
        return at === null || known <= at;
      };
      // The hovered or selected entity's label on a plate in the site's colours (Sigma's own is white).
      const plate: NodeHoverDrawingFunction = (ctx, d, st) => {
        const text = d.label ?? "";
        ctx.font = `600 ${st.labelSize}px ${st.labelFont}`;
        const w = ctx.measureText(text).width, h = st.labelSize + 8, x = d.x + d.size + 3;
        ctx.fillStyle = ink.current.surface;
        ctx.strokeStyle = ink.current.border;
        ctx.beginPath();
        ctx.arc(d.x, d.y, d.size + 2, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
        if (!text) return;
        ctx.fillRect(x, d.y - h / 2, w + 10, h);
        ctx.strokeRect(x, d.y - h / 2, w + 10, h);
        ctx.fillStyle = ink.current.text;
        ctx.fillText(text, x + 5, d.y + st.labelSize / 3);
      };
      const s = new SigmaCtor(g, box.current, {
        renderEdgeLabels: true,
        enableEdgeEvents: true,
        defaultEdgeType: "straight",
        edgeProgramClasses: { straight: EdgeArrowProgram, curved: curve.EdgeCurvedArrowProgram },
        labelColor: { color: c.text },
        edgeLabelColor: { color: c.muted },
        labelSize: 13,
        edgeLabelSize: 11,
        labelFont: "inherit",
        edgeLabelFont: "inherit",
        labelRenderedSizeThreshold: 4,
        zIndex: true,
        defaultDrawNodeHover: plate,
        // Each entity type its own shape (shapes.ts), tinted with the node colour.
        defaultNodeType: "shape",
        nodeProgramClasses: { shape: createNodeImageProgram({ drawingMode: "color", keepWithinCircle: false, padding: 0, correctCentering: false, size: { mode: "force", value: 128 }, drawHover: plate }) },
        nodeReducer: (n, attrs) => {
          const { hidden, highlight, focus } = state.current;
          if (hidden.has(attrs.kind) || !shown(attrs.known)) return { ...attrs, hidden: true };
          const { at, fresh } = state.current;
          // While the timeline plays, the entities in the newest facts are named.
          if (fresh && at !== null && g.someEdge(n, (_, a) => a.known <= at && a.known > at - FRESH_MS))
            return { ...attrs, zIndex: 2, forceLabel: true };
          const around = nearby.current;
          if (around)
            return around.has(n)
              ? { ...attrs, zIndex: 1, forceLabel: true, highlighted: n === (hover.current ?? focus) }
              : { ...attrs, color: ink.current.border, label: "", zIndex: 0 };
          if (!highlight.size) return attrs;
          return g.someEdge(n, (e) => highlight.has(e))
            ? { ...attrs, zIndex: 1, highlighted: true }
            : { ...attrs, color: ink.current.border, label: "", zIndex: 0 };
        },
        edgeReducer: (e, attrs) => {
          const { hidden, highlight, at, fresh, focusEdge } = state.current;
          if (hidden.has(attrs.kind) || !shown(attrs.known)) return { ...attrs, hidden: true };
          const ended = at === null ? attrs.invalid : attrs.endKnown <= at;
          const isNew = fresh && at !== null && attrs.known > at - FRESH_MS;
          const base = ended
            ? { ...attrs, color: faint(attrs.tint, ink.current.bg), size: attrs.w * 0.55, label: `${attrs.label} (ended)` }
            : isNew
              ? { ...attrs, color: ink.current.accent, size: attrs.w + 1.8, zIndex: 2 }
              : { ...attrs, color: attrs.tint, size: attrs.w, zIndex: 0 };
          const [a, b] = g.extremities(e);
          if (focusEdge && !hover.current)
            return e === focusEdge
              ? { ...base, color: ink.current.accent, size: 3, zIndex: 2, forceLabel: true }
              : nearby.current?.has(a) || nearby.current?.has(b)
                ? base
                : { ...base, color: ink.current.border, label: "", zIndex: 0 };
          const center = hover.current ?? state.current.focus;
          if (center)
            return a === center || b === center
              ? { ...base, size: base.size + 1, zIndex: 1, forceLabel: true }
              : { ...base, color: ink.current.border, label: "", zIndex: 0 };
          // A large drawing names its facts only around an entity or a highlight.
          if (!highlight.size) return g.size > 250 ? { ...base, label: "" } : base;
          return highlight.has(e)
            ? { ...base, color: ink.current.accent, size: 2.5, zIndex: 1 }
            : { ...base, color: ink.current.border, label: "", zIndex: 0 };
        },
      });
      s.on("clickNode", ({ node }) => state.current.onNode(node));
      s.on("clickEdge", ({ edge }) => state.current.onEdge(edge));
      s.on("clickStage", () => state.current.onStage());
      s.on("enterNode", ({ node }) => { hover.current = node; ring(); });
      s.on("leaveNode", () => { hover.current = null; ring(); });
      graph.current = g;
      sigma.current = s;
      bend.current = (gr) => {
        curve.indexParallelEdgesIndex(gr, { edgeIndexAttribute: "pi", edgeMinIndexAttribute: "pmin", edgeMaxIndexAttribute: "pmax" });
        gr.forEachEdge((e, a) => {
          if (typeof a.pi !== "number" || !a.pmax) gr.mergeEdgeAttributes(e, { type: "straight" });
          else gr.mergeEdgeAttributes(e, {
            type: typeof a.pmin === "number" && !a.pi ? "straight" : "curved",
            curvature: curvature(a.pi, a.pmax, curve.DEFAULT_EDGE_CURVATURE),
          });
        });
      };
      merge();
    })();
    return () => {
      dead = true;
      sigma.current?.kill();
      sigma.current = null;
      graph.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Recompute the lit neighbourhood after a hover or a selection.
  function ring() {
    const g = graph.current, { focus, focusEdge } = state.current, center = hover.current ?? focus;
    if (g && center && g.hasNode(center)) nearby.current = new Set([center, ...g.neighbors(center)]);
    else if (g && focusEdge && g.hasEdge(focusEdge)) nearby.current = new Set(g.extremities(focusEdge));
    else nearby.current = null;
    sigma.current?.refresh({ skipIndexation: true });
  }

  // Add what is new in the payload.
  async function merge() {
    const g = graph.current, s = sigma.current;
    if (!g || !s) return;
    const { nodes, edges } = state.current;
    const hue = palette(box.current ?? document.documentElement);
    let added = 0;
    const thin = edges.length > 400 ? 0.5 : 1;
    const big = nodes.length > 200; // smaller marks when there are many, so they do not cover each other
    for (const n of nodes) {
      const size = big ? 2 + Math.min(10, Math.sqrt(n.degree) * 1.1) : 4 + Math.min(14, Math.sqrt(n.degree) * 2.5);
      if (g.hasNode(n.id)) {
        g.mergeNodeAttributes(n.id, { size, label: n.name });
        continue;
      }
      // Start a new entity beside an entity it is linked to, so the layout settles quickly.
      const link = edges.find((e) => (e.source === n.id && g.hasNode(e.target)) || (e.target === n.id && g.hasNode(e.source)));
      const anchor = link ? (link.source === n.id ? link.target : link.source) : null;
      const at = anchor ? g.getNodeAttributes(anchor) : { x: 0, y: 0 };
      const k = nodeKind(n.labels);
      g.addNode(n.id, {
        label: n.name, size, color: hue[k.hue], kind: k.key, hue: k.hue, known: 0, image: shapeImage(k.hue),
        x: at.x + (Math.random() - 0.5) * 10, y: at.y + (Math.random() - 0.5) * 10,
      });
      added++;
    }
    let moved = false;
    for (const e of edges) {
      // When it became known and when it ended: refreshed on every payload, since a later text
      // can end a fact already drawn (the page keeps the undated copy of a fact once it has one).
      const time = {
        known: e.known_at ? ms(e.known_at) : 0,
        endKnown: e.ended_known_at ? ms(e.ended_known_at) : NEVER,
        invalid: !!e.invalid_at,
      };
      if (g.hasEdge(e.id)) {
        const a = g.getEdgeAttributes(e.id);
        if (a.known !== time.known || a.endKnown !== time.endKnown || a.invalid !== time.invalid) {
          g.mergeEdgeAttributes(e.id, time);
          moved = true;
        }
        continue;
      }
      if (!g.hasNode(e.source) || !g.hasNode(e.target)) continue;
      const k = edgeKind(e.name);
      g.addDirectedEdgeWithKey(e.id, e.source, e.target, {
        label: label(e.name), w: 1.8 * thin, size: 1.8 * thin, tint: hue[k.hue], color: hue[k.hue], kind: k.key, hue: k.hue,
        ...time,
      });
      added++;
    }
    if (added || moved) {
      // An entity shows from its first fact on.
      g.forEachNode((n) => {
        let first = NEVER;
        g.forEachEdge(n, (_, a) => { first = Math.min(first, a.known); });
        g.setNodeAttribute(n, "known", first === NEVER ? 0 : first);
      });
    }
    if (added) {
      bend.current?.(g);
      const { default: fa2 } = await import("graphology-layout-forceatlas2");
      const settings = fa2.inferSettings(g);
      // Many entities: more passes and more repulsion, so clusters separate instead of piling up.
      const many = g.order > 200;
      fa2.assign(g, {
        iterations: g.order > 2000 ? 80 : many ? 250 : 120,
        settings: { ...settings, barnesHutOptimize: g.order > 500, scalingRatio: many ? 30 : settings.scalingRatio, gravity: many ? 0.5 : settings.gravity, adjustSizes: !many },
      });
    }
    s.setSetting("labelRenderedSizeThreshold", g.order > 300 ? 8 : 4);
    ring();
    s.refresh();
  }

  useEffect(() => {
    merge();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [p.nodes, p.edges]);

  // The site switches theme by an attribute on <html> or by the system setting: repaint then.
  useEffect(() => {
    function repaint() {
      const g = graph.current, s = sigma.current;
      if (!g || !s || !box.current) return;
      const c = tokens(box.current), hue = palette(box.current);
      ink.current = c;
      s.setSetting("labelColor", { color: c.text });
      s.setSetting("edgeLabelColor", { color: c.muted });
      g.forEachNode((n, a) => g.setNodeAttribute(n, "color", hue[a.hue as keyof typeof hue]));
      g.forEachEdge((e, a) => g.setEdgeAttribute(e, "tint", hue[a.hue as keyof typeof hue]));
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

  // Go to the selected entity or fact.
  useEffect(() => {
    ring();
    const s = sigma.current, g = graph.current;
    if (!s || !g) return;
    const go = (x: number, y: number) =>
      s.getCamera().animate({ x, y, ratio: Math.min(s.getCamera().ratio, 0.35) }, { duration: 500 });
    if (p.focus && g.hasNode(p.focus)) {
      const d = s.getNodeDisplayData(p.focus);
      if (d) go(d.x, d.y);
    } else if (p.focusEdge && g.hasEdge(p.focusEdge)) {
      const [a, b] = g.extremities(p.focusEdge).map((n) => s.getNodeDisplayData(n));
      if (a && b) go((a.x + b.x) / 2, (a.y + b.y) / 2);
    }
  }, [p.focus, p.focusEdge]);

  useEffect(() => {
    sigma.current?.refresh({ skipIndexation: true });
  }, [p.highlight, p.hidden, p.at, p.fresh]);

  const cam = () => sigma.current?.getCamera();
  return (
    <>
      <div ref={box} className="cx-canvas" aria-label="Knowledge graph" />
      <div className="cx-tools" role="toolbar" aria-label="View">
        <button onClick={p.onFlip} aria-label="Show in three dimensions" title="3D" className="cx-flip">3D</button>
        <button onClick={() => cam()?.animatedZoom({ duration: 250 })} aria-label="Zoom in" title="Zoom in">+</button>
        <button onClick={() => cam()?.animatedUnzoom({ duration: 250 })} aria-label="Zoom out" title="Zoom out">−</button>
        <button onClick={() => cam()?.animatedReset({ duration: 350 })} aria-label="Fit the whole graph" title="Fit">⤢</button>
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

/** Empties the drawing when the graph or the size changes: the page then loads a new view. */
export function graphKey(graph: string, limit: number) {
  return `${graph}|${limit}`;
}
