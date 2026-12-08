"use client";

import { useEffect, useRef, useState } from "react";
import type * as Three from "three";
import type { GraphEdge, GraphNode } from "./api";
import { edgeKind, nodeKind, palette, type Hue } from "./kinds";
import { SHAPES } from "./shapes";
import { FRESH_MS, ms } from "./time";
import { NEVER, faint, label, tokens, type CanvasProps } from "./GraphCanvas";

// What the 3D drawing holds. The force engine adds x, y, z to an entity and replaces a fact's
// source and target ids with the entities themselves once it has read them.
type N = { id: string; name: string; kind: string; hue: Hue; val: number; degree: number; known: number; x?: number; y?: number; z?: number };
type L = {
  id: string; source: string | N; target: string | N; label: string; kind: string; hue: Hue;
  known: number; endKnown: number; invalid: boolean; curve: number;
};
// The three.js parts of one entity, kept so a repaint changes materials instead of rebuilding.
type Mark = { group: Three.Group; body: Three.MeshStandardMaterial; ring: Three.Mesh; tag: Three.Sprite | null; tagInk: string; r: number };
type FG = import("3d-force-graph").ForceGraph3DInstance;
type T = typeof Three;

const end = (v: string | N) => (typeof v === "string" ? v : v.id);
const REL = 4; // radius of an entity of value 1; a mark's radius is REL × cube root of its value
const TAGS = { idle: 10, around: 30 }; // how many entities are named at rest and around a selection

/**
 * The same graph drawn in three dimensions with 3d-force-graph (three.js), loaded only when the
 * reader asks for it. It reads the same props as the 2D drawing, so the date, the legend, a
 * search and a selection carry over. Entities are solids shaped by type (shapes.ts); the best
 * connected are named, and around a selection its neighbours are; fog fades what is far away,
 * so depth reads at a glance. Off the selection, marks dim and turn see-through. The view never
 * turns by itself: a moving mark is hard to click. A fact lights under the pointer and a click
 * opens it in the inspector, as in 2D.
 */
export function GraphCanvas3D(p: CanvasProps) {
  const box = useRef<HTMLDivElement>(null);
  const fg = useRef<FG | null>(null);
  const three = useRef<T | null>(null);
  const state = useRef(p);
  state.current = p;
  const hover = useRef<string | null>(null);
  const hoverLink = useRef<string | null>(null); // the fact under the pointer, lit so a click lands on what is seen
  const nearby = useRef<Set<string> | null>(null);
  const ink = useRef(tokens(null));
  const hue = useRef<Record<string, string>>({});
  const held = useRef<{ nodes: Map<string, N>; links: Map<string, L> }>({ nodes: new Map(), links: new Map() });
  const marks = useRef(new Map<string, Mark>());
  const lines = useRef(new Map<string, Three.LineBasicMaterial>());
  const radius = useRef(200); // the graph's rough radius, for the fog
  const fitted = useRef(false);
  const queued = useRef(false);
  const repaint = useRef<ReturnType<typeof setTimeout> | null>(null);
  const lastAt = useRef<number | null>(null);
  const [failed, setFailed] = useState(false); // no WebGL context: say so instead of a blank box

  const shown = (known: number) => state.current.at === null || known <= state.current.at;
  const on = (n?: N) => !!n && !state.current.hidden.has(n.kind) && shown(n.known);
  const node = (v: string | N) => (typeof v === "string" ? held.current.nodes.get(v) : v);

  // Recompute the lit neighbourhood after a hover or a selection.
  function ring() {
    const { focus, focusEdge } = state.current, center = hover.current ?? focus;
    const { links } = held.current;
    if (center && held.current.nodes.has(center)) {
      const near = new Set([center]);
      for (const l of links.values()) {
        const a = end(l.source), b = end(l.target);
        if (a === center && shown(l.known)) near.add(b);
        if (b === center && shown(l.known)) near.add(a);
      }
      nearby.current = near;
    } else if (focusEdge && links.has(focusEdge)) {
      const l = links.get(focusEdge)!;
      nearby.current = new Set([end(l.source), end(l.target)]);
    } else nearby.current = null;
  }

  // ---- marks -------------------------------------------------------------------------------

  function solid(T: T, s: (typeof SHAPES)[Hue]["solid"], r: number): Three.BufferGeometry {
    switch (s) {
      case "cube": return new T.BoxGeometry(r * 1.6, r * 1.6, r * 1.6);
      case "octahedron": return new T.OctahedronGeometry(r * 1.35);
      case "cone": return new T.ConeGeometry(r * 1.1, r * 2, 28);
      case "hexagon": return new T.CylinderGeometry(r * 1.05, r * 1.05, r * 1.1, 6);
      case "dodecahedron": return new T.DodecahedronGeometry(r * 1.15);
      default: return new T.SphereGeometry(r, 28, 20);
    }
  }

  function build(n: N): Three.Object3D {
    const T = three.current!;
    const had = marks.current.get(n.id);
    if (had) return had.group;
    const r = REL * Math.cbrt(n.val);
    const geo = solid(T, SHAPES[n.hue].solid, r);
    const body = new T.MeshStandardMaterial({ color: hue.current[n.hue], roughness: 0.42, metalness: 0.12, transparent: true });
    const mesh = new T.Mesh(geo, body);
    if (SHAPES[n.hue].solid === "hexagon") mesh.rotation.x = Math.PI / 2; // face the default view
    // The selection's outline: the same solid, larger, drawn from behind in the accent colour.
    const ring = new T.Mesh(geo, new T.MeshBasicMaterial({ color: ink.current.accent, side: T.BackSide, transparent: true, opacity: 0.75 }));
    ring.scale.setScalar(1.22);
    ring.visible = false;
    const group = new T.Group();
    group.add(mesh, ring);
    marks.current.set(n.id, { group, body, ring, tag: null, tagInk: "", r });
    // The library builds marks on its next tick, after a paint: paint again once they exist.
    if (!queued.current) {
      queued.current = true;
      requestAnimationFrame(() => { queued.current = false; paint(); });
    }
    return group;
  }

  // A name on a plate in the page's colours, drawn on top of everything so it stays readable.
  function tag(n: N, m: Mark): Three.Sprite {
    const key = `${ink.current.surface}|${ink.current.text}|${ink.current.border}`;
    if (m.tag && m.tagInk === key) return m.tag;
    const T = three.current!;
    if (m.tag) { m.group.remove(m.tag); m.tag.material.map?.dispose(); m.tag.material.dispose(); }
    const px = 30, pad = 12, c = document.createElement("canvas"), x = c.getContext("2d")!;
    const font = `600 ${px}px ${getComputedStyle(box.current ?? document.body).fontFamily}`;
    x.font = font;
    const w = Math.ceil(x.measureText(n.name).width) + pad * 2, h = px + pad;
    c.width = w * 2; c.height = h * 2;
    x.scale(2, 2);
    x.font = font;
    x.fillStyle = ink.current.surface;
    x.strokeStyle = ink.current.border;
    x.lineWidth = 2;
    x.beginPath();
    x.roundRect(1, 1, w - 2, h - 2, 8);
    x.fill();
    x.stroke();
    x.fillStyle = ink.current.text;
    x.textBaseline = "middle";
    x.fillText(n.name, pad, h / 2 + 1);
    const map = new T.CanvasTexture(c);
    map.colorSpace = T.SRGBColorSpace;
    map.anisotropy = 4;
    const s = new T.Sprite(new T.SpriteMaterial({ map, depthTest: false, transparent: true, fog: false, sizeAttenuation: false }));
    const height = 0.026; // a share of the view's height: names keep one size at any zoom
    s.scale.set((height * w) / h, height, 1);
    s.center.set(0.5, 0);
    s.position.set(0, m.r * 1.3, 0);
    s.renderOrder = 10;
    s.visible = false;
    m.group.add(s);
    m.tag = s;
    m.tagInk = key;
    return s;
  }

  // ---- paint -------------------------------------------------------------------------------

  // Which entities are named: around a selection its neighbours, else a search's, else the
  // newest while the timeline plays, else the best connected. Fewer names, more legible.
  function named(newest: Set<string>): Set<string> {
    const { highlight } = state.current;
    const top = (ids: Iterable<string>, k: number) =>
      new Set([...ids].map((id) => held.current.nodes.get(id)).filter((n): n is N => on(n)).sort((a, b) => b.degree - a.degree).slice(0, k).map((n) => n.id));
    if (nearby.current) {
      const t = top(nearby.current, TAGS.around);
      const c = hover.current ?? state.current.focus;
      if (c) t.add(c);
      return t;
    }
    if (highlight.size) {
      const ends: string[] = [];
      for (const id of highlight) { const l = held.current.links.get(id); if (l) ends.push(end(l.source), end(l.target)); }
      return top(ends, TAGS.around);
    }
    if (newest.size) return top(newest, TAGS.idle);
    return top(held.current.nodes.keys(), TAGS.idle);
  }

  // Colour, opacity and names, set on the materials directly: no object is rebuilt.
  function paint() {
    const T = three.current, g = fg.current;
    if (!T || !g) return;
    const { highlight, at, fresh, focus, focusEdge } = state.current, c = ink.current;
    const newest = new Set<string>();
    if (fresh && at !== null)
      for (const l of held.current.links.values())
        if (l.known <= at && l.known > at - FRESH_MS) newest.add(end(l.source)).add(end(l.target));
    const lit = (id: string) => {
      if (nearby.current) return nearby.current.has(id);
      if (highlight.size) {
        for (const e of highlight) { const l = held.current.links.get(e); if (l && (end(l.source) === id || end(l.target) === id)) return true; }
        return false;
      }
      return true;
    };
    const names = named(newest);
    const picked = new Set<string>();
    if (focus) picked.add(focus);
    else if (focusEdge && held.current.links.has(focusEdge)) { const l = held.current.links.get(focusEdge)!; picked.add(end(l.source)).add(end(l.target)); }
    for (const n of held.current.nodes.values()) {
      const m = marks.current.get(n.id);
      if (!m) continue;
      const bright = lit(n.id) || newest.has(n.id) || picked.has(n.id);
      m.body.color.set(bright ? hue.current[n.hue] : c.border);
      m.body.opacity = bright ? 1 : 0.14;
      m.body.depthWrite = bright;
      m.body.emissive.set(bright ? hue.current[n.hue] : "#000000");
      m.body.emissiveIntensity = newest.has(n.id) ? 0.55 : 0.16;
      (m.ring.material as Three.MeshBasicMaterial).color.set(c.accent);
      m.ring.visible = picked.has(n.id);
      if (names.has(n.id)) tag(n, m).visible = true;
      else if (m.tag) m.tag.visible = false;
    }
    for (const l of held.current.links.values()) {
      const mat = lines.current.get(l.id);
      if (!mat) continue;
      const look = linkLook(l, newest.size > 0);
      mat.color.set(look.color);
      mat.opacity = look.opacity;
      const arrow = (l as unknown as { __arrowObj?: Three.Mesh }).__arrowObj;
      if (arrow) {
        (arrow.material as Three.MeshLambertMaterial).color.set(look.color);
        (arrow.material as Three.MeshLambertMaterial).opacity = Math.min(1, look.opacity * 1.6);
        arrow.visible = look.opacity > 0.2;
      }
    }
    g.backgroundColor(c.bg);
    const scene = g.scene();
    if (scene.fog) (scene.fog as Three.Fog).color.set(c.bg);
  }

  // A fact's colour and opacity, by the same rules as the 2D drawing.
  function linkLook(l: L, playing: boolean): { color: string; opacity: number } {
    const { highlight, at, fresh, focusEdge, focus } = state.current, c = ink.current;
    const tint = hue.current[l.hue];
    const ended = at === null ? l.invalid : l.endKnown <= at;
    const isNew = fresh && at !== null && l.known > at - FRESH_MS;
    const dim = { color: c.border, opacity: 0.07 };
    if (hoverLink.current === l.id) return { color: c.accent, opacity: 1 };
    const base = ended ? { color: faint(tint, c.bg), opacity: 0.35 } : isNew ? { color: c.accent, opacity: 1 } : { color: tint, opacity: playing ? 0.25 : 0.45 };
    const a = end(l.source), b = end(l.target);
    if (focusEdge && !hover.current)
      return l.id === focusEdge ? { color: c.accent, opacity: 1 } : nearby.current?.has(a) && nearby.current?.has(b) ? base : dim;
    const center = hover.current ?? focus;
    if (center) return a === center || b === center ? { ...base, opacity: Math.max(0.85, base.opacity) } : dim;
    if (!highlight.size) return base;
    return highlight.has(l.id) ? { color: c.accent, opacity: 1 } : dim;
  }

  // What is hidden by the legend or not yet known by the date: the library drops it, so it
  // can be neither seen nor clicked. A fact shows only with both its entities, as in 2D.
  function filter() {
    const g = fg.current;
    if (!g) return;
    const { hidden } = state.current;
    g.nodeVisibility((n) => on(n as N))
      .linkVisibility((l) => !hidden.has((l as L).kind) && shown((l as L).known) && on(node((l as L).source)) && on(node((l as L).target)));
    later();
  }

  // The library applies a change on a debounced digest, after which it has reset what paint set
  // on arrows: paint again once it has run.
  function later() {
    if (repaint.current) clearTimeout(repaint.current);
    repaint.current = setTimeout(() => { repaint.current = null; paint(); }, 20);
  }

  // ---- data --------------------------------------------------------------------------------

  // Add what is new in the payload; keep what is held, so the layout does not restart from nothing.
  function merge() {
    const g = fg.current, T = three.current;
    if (!g || !T) return;
    const { nodes, edges } = state.current;
    const { nodes: hn, links: hl } = held.current;
    const big = nodes.length > 200;
    let added = 0;
    for (const n of nodes as GraphNode[]) {
      const val = big ? 1 + Math.sqrt(n.degree) * 0.55 : 1 + Math.sqrt(n.degree) * 0.9;
      const had = hn.get(n.id);
      if (had) { had.name = n.name; had.degree = n.degree; continue; }
      const k = nodeKind(n.labels);
      hn.set(n.id, { id: n.id, name: n.name, kind: k.key, hue: k.hue, val, degree: n.degree, known: 0 });
      added++;
    }
    for (const e of edges as GraphEdge[]) {
      const time = { known: e.known_at ? ms(e.known_at) : 0, endKnown: e.ended_known_at ? ms(e.ended_known_at) : NEVER, invalid: !!e.invalid_at };
      const had = hl.get(e.id);
      if (had) { Object.assign(had, time); continue; }
      if (!hn.has(e.source) || !hn.has(e.target)) continue;
      const k = edgeKind(e.name);
      hl.set(e.id, { id: e.id, source: e.source, target: e.target, label: label(e.name), kind: k.key, hue: k.hue, curve: 0, ...time });
      lines.current.set(e.id, new T.LineBasicMaterial({ color: hue.current[k.hue], transparent: true, opacity: 0.45, depthWrite: false }));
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
      group.forEach((l, i) => { l.curve = group.length < 2 ? 0 : (0.18 + 0.14 * Math.floor(i / 2)) * (i % 2 ? -1 : 1); });
    if (added) g.graphData({ nodes: [...hn.values()], links: [...hl.values()] });
    filter();
    ring();
    paint();
  }

  // A fact's hover label: what it says and between whom; a click opens the rest.
  function tip(l: L): string {
    const f = state.current.edges.find((e) => e.id === l.id);
    const a = node(l.source)?.name ?? "?", b = node(l.target)?.name ?? "?";
    return `<b>${esc(l.label)}</b>: ${esc(a)} → ${esc(b)}${f?.fact ? `<br>${esc(f.fact)}` : ""}<br><i>Click for details</i>`;
  }

  // ---- camera ------------------------------------------------------------------------------

  type Orbit = { target: Three.Vector3; enableDamping: boolean; addEventListener: (t: string, f: () => void) => void };
  const orbit = () => fg.current?.controls() as unknown as Orbit | undefined;

  // Fog from just in front of the graph to just behind it, so near marks are crisp and far
  // ones fade: the depth cue a flat screen otherwise lacks.
  function fog() {
    const g = fg.current, o = orbit();
    if (!g || !o) return;
    const f = g.scene().fog as Three.Fog | null;
    if (!f) return;
    const d = g.camera().position.distanceTo(o.target);
    f.near = Math.max(1, d - radius.current * 0.3);
    f.far = d + radius.current * 1.8;
  }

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
    const r = Math.hypot(t.x, t.y, t.z) || 1, d = 160;
    g.cameraPosition({ x: t.x * (1 + d / r), y: t.y * (1 + d / r), z: t.z * (1 + d / r) }, t, 900);
    return true;
  }

  function fit(ms: number) {
    const g = fg.current;
    if (!g) return;
    const b = g.getGraphBbox();
    if (b) radius.current = Math.max(60, ...b.x.map(Math.abs), ...b.y.map(Math.abs), ...b.z.map(Math.abs));
    g.zoomToFit(ms, 30);
  }

  // ---- lifecycle ---------------------------------------------------------------------------

  // Create the drawing once.
  useEffect(() => {
    let dead = false;
    let resize: ResizeObserver | null = null;
    (async () => {
      const [{ default: ForceGraph3D }, T] = await Promise.all([import("3d-force-graph"), import("three")]);
      if (dead || !box.current) return;
      three.current = T;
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
        .nodeRelSize(REL)
        .nodeThreeObject((n) => build(n as N))
        .nodeLabel((n) => esc((n as N).name))
        .linkLabel((l) => tip(l as L))
        .linkWidth(0)
        .linkMaterial((l) => lines.current.get((l as L).id) ?? null)
        .linkCurvature("curve")
        .linkDirectionalArrowLength(2.6)
        // The library rewrites arrow colours on every digest: give it the current colour.
        .linkDirectionalArrowColor((l) => linkLook(l as L, false).color)
        .linkDirectionalArrowRelPos(1)
        .linkDirectionalArrowResolution(10)
        .linkDirectionalParticleWidth(1.8)
        .linkDirectionalParticleSpeed(0.012)
        .linkDirectionalParticleColor(() => ink.current.accent)
        // How near, in world units, the pointer must pass a line to hit it: lines are 1 px wide.
        .linkHoverPrecision(5)
        .warmupTicks(40)
        .cooldownTicks(160)
        .onEngineStop(() => {
          // Once the first layout settles: go to what is selected (the 2D view may have chosen
          // it), or fit the whole graph.
          if (fitted.current || fly()) return;
          fitted.current = true;
          fit(700);
        })
        .onNodeClick((n) => state.current.onNode((n as N).id))
        .onLinkClick((l) => state.current.onEdge((l as L).id))
        .onBackgroundClick(() => state.current.onStage())
        .onNodeHover((n) => {
          hover.current = n ? (n as N).id : null;
          el.style.cursor = n ? "pointer" : "";
          ring();
          paint();
        })
        .onLinkHover((l) => {
          const id = l ? (l as L).id : null;
          if (id === hoverLink.current) return;
          hoverLink.current = id;
          el.style.cursor = l ? "pointer" : "";
          paint();
        });
      // Lighting: a soft fill so no face goes black, and a key light for the shapes' edges.
      g.lights([new T.AmbientLight(0xffffff, 1.6), new T.DirectionalLight(0xffffff, 2.4), new T.HemisphereLight(0xffffff, 0x445566, 0.8)]);
      g.lights()[1].position.set(1, 1.4, 1.2);
      g.scene().fog = new T.Fog(ink.current.bg, 1, 2000);
      g.d3Force("charge")?.strength(-90);
      (g.d3Force("link") as unknown as { distance?: (d: number) => void } | undefined)?.distance?.(34);
      const o = orbit();
      if (o) {
        o.enableDamping = true;
        o.addEventListener("change", fog);
      }
      fg.current = g;
      resize = new ResizeObserver(() => { if (box.current) g.width(box.current.clientWidth).height(box.current.clientHeight); });
      resize.observe(el);
      merge();
      fit(0);
      fog();
    })();
    return () => {
      dead = true;
      resize?.disconnect();
      if (repaint.current) clearTimeout(repaint.current);
      // Free the WebGL context now: toggling 2D/3D would otherwise pile contexts up until the
      // browser's limit, since the renderer's dispose does not release it.
      fg.current?.renderer().forceContextLoss();
      fg.current?._destructor();
      fg.current = null;
      for (const m of marks.current.values()) { m.tag?.material.map?.dispose(); m.tag?.material.dispose(); }
      marks.current.clear();
      lines.current.clear();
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

  useEffect(() => {
    ring();
    paint();
    fly();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [p.focus, p.focusEdge]);

  useEffect(() => {
    filter();
    ring();
    paint();
    // While the timeline plays, each fact first known since the last step sends a dot along its line.
    const g = fg.current, prev = lastAt.current;
    lastAt.current = p.at;
    if (g && p.fresh && p.at !== null && prev !== null && p.at > prev && !matchMedia("(prefers-reduced-motion: reduce)").matches)
      for (const l of held.current.links.values()) if (l.known > prev && l.known <= p.at && on(node(l.source)) && on(node(l.target))) g.emitParticle(l);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [p.highlight, p.hidden, p.at, p.fresh]);

  // Zoom moves the camera toward or away from the point it orbits, keeping the direction.
  function zoom(f: number) {
    const g = fg.current, o = orbit();
    if (!g || !o) return;
    const c = g.cameraPosition(), t = o.target;
    g.cameraPosition({ x: t.x + (c.x - t.x) * f, y: t.y + (c.y - t.y) * f, z: t.z + (c.z - t.z) * f }, { x: t.x, y: t.y, z: t.z }, 250);
  }

  return (
    <>
      <div ref={box} className="cx-canvas cx-canvas-3d" aria-label="Knowledge graph in three dimensions" />
      {failed && <p className="cx-empty">This browser could not start a 3D drawing (WebGL). Press 2D to go back.</p>}
      <p className="cx-hint" aria-hidden>Drag to turn · scroll to zoom · right-drag to pan</p>
      <div className="cx-tools" role="toolbar" aria-label="View">
        <button onClick={p.onFlip} aria-label="Show in two dimensions" title="2D" className="cx-flip">2D</button>
        <button onClick={() => zoom(0.7)} aria-label="Zoom in" title="Zoom in">+</button>
        <button onClick={() => zoom(1 / 0.7)} aria-label="Zoom out" title="Zoom out">−</button>
        <button onClick={() => fit(500)} aria-label="Fit the whole graph" title="Fit">⤢</button>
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
