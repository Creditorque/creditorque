"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";

// The menu: four places, three of them with the pages inside. The brand link goes home, so
// "Overview" under Platform is the only other way back there.
type Item = { href: string; label: string; note: string };
type Part = { title?: string; items: Item[] };
type Group = { id: string; label: string; href: string; live?: boolean; on: (p: string) => boolean; parts?: Part[] };

const MENU: Group[] = [
  { id: "platform", label: "Platform", href: "/", on: (p) => p === "/" || p.startsWith("/capabilities"),
    parts: [
      { items: [{ href: "/", label: "Overview", note: "The flywheel, the PM's role, the rules" }] },
      { title: "The stages", items: [
        { href: "/capabilities/knowledge/", label: "Knowledge Engine", note: "Knowledge layer and PM skills" },
        { href: "/capabilities/signals/", label: "Signal Forge", note: "Predictive signals" },
        { href: "/capabilities/studio/", label: "Agent Studio", note: "Agents propose; a referee judges" },
        { href: "/capabilities/credit/", label: "Systematic Credit", note: "Agent judgement, fixed rails" },
      ] },
    ] },
  { id: "flywheel", label: "Flywheel", href: "/flywheel/",
    on: (p) => p.startsWith("/flywheel") || p.startsWith("/notebook/flywheel"),
    parts: [{ items: [
      { href: "/flywheel/", label: "How it works", note: "Five stages, one loop" },
      { href: "/flywheel/detail/", label: "In detail", note: "Every step, and every limit" },
      { href: "/notebook/flywheel/", label: "Acceptance tests", note: "What the prototype proves" },
    ] }] },
  { id: "context", label: "Context Layer", href: "/context/", live: true, on: (p) => p.startsWith("/context") },
  { id: "notebook", label: "Lab Notebook", href: "/notebook/",
    on: (p) => p.startsWith("/notebook") && !p.startsWith("/notebook/flywheel"),
    parts: [
      { items: [{ href: "/notebook/", label: "Overview", note: "The evidence behind each stage" }] },
      { title: "Results", items: [
        { href: "/notebook/p4/", label: "Knowledge layer", note: "Extraction and alerts" },
        { href: "/notebook/p3/", label: "Predictive signals", note: "Skill and calibration" },
        { href: "/notebook/p5/", label: "Research agent", note: "LLM hypotheses, all judged" },
        { href: "/notebook/p2/", label: "Evaluator", note: "The referee's own tests" },
        { href: "/notebook/p1/", label: "Systematic credit", note: "Gross and net of costs" },
      ] },
      { title: "The record", items: [
        { href: "/notebook/journey/", label: "Journey", note: "What worked, what did not" },
        { href: "/notebook/trials/", label: "Trials", note: "Every idea and its verdict" },
        { href: "/notebook/progress/", label: "Progress", note: "Each release" },
        { href: "/notebook/journal/", label: "Journal", note: "The build, step by step" },
        { href: "/notebook/decisions/", label: "Decisions", note: "Choices and why" },
      ] },
    ] },
];

function Chevron() {
  return (
    <svg width="10" height="10" viewBox="0 0 10 10" aria-hidden="true" className="chev">
      <path d="M2 3.5 5 6.5 8 3.5" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

function Panel({ g, path, done }: { g: Group; path: string; done: () => void }) {
  return (
    <div className={`nav-panel${(g.parts?.length ?? 0) > 2 ? " wide" : ""}`}>
      {g.parts?.map((p, i) => (
        <div key={i} className="nav-part">
          {p.title && <span className="label">{p.title}</span>}
          {p.items.map((it) => (
            <Link key={it.href} href={it.href} className={path === it.href ? "here" : ""}
              aria-current={path === it.href ? "page" : undefined} onClick={done}>
              <b>{it.label}</b><span>{it.note}</span>
            </Link>
          ))}
        </div>
      ))}
    </div>
  );
}

export function Nav() {
  const path = usePathname();
  const [open, setOpen] = useState<string | null>(null); // which group's panel shows
  const [sheet, setSheet] = useState(false); // the whole menu, on narrow screens
  const ref = useRef<HTMLElement>(null);
  const hovered = useRef(false); // a panel a mouse opened stays open when that mouse clicks
  const sheetOpen = useRef(false);
  sheetOpen.current = sheet;

  // A link to the page already shown changes no path, so a click closes the menu itself too.
  const close = () => { setOpen(null); setSheet(false); hovered.current = false; };
  useEffect(close, [path]);
  useEffect(() => {
    const away = (e: PointerEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) { setOpen(null); setSheet(false); }
    };
    // Escape closes, and focus inside the menu goes back to the button that opened it.
    const esc = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      const at = document.activeElement;
      if (ref.current && at && ref.current.contains(at)) {
        const owner = sheetOpen.current ? ref.current.querySelector<HTMLElement>(".nav-toggle")
          : at.closest("li")?.querySelector<HTMLElement>("button");
        owner?.focus();
      }
      setOpen(null); setSheet(false);
    };
    document.addEventListener("pointerdown", away);
    document.addEventListener("keydown", esc);
    return () => { document.removeEventListener("pointerdown", away); document.removeEventListener("keydown", esc); };
  }, []);

  return (
    <nav id="nav" ref={ref} className={sheet ? "sheet" : ""} aria-label="Main">
      <button type="button" className="nav-toggle" aria-expanded={sheet} aria-controls="nav-list"
        onClick={() => setSheet((s) => !s)}>
        <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">
          <path d={sheet ? "M4 4l8 8M12 4l-8 8" : "M2 4h12M2 8h12M2 12h12"} stroke="currentColor"
            strokeWidth="1.6" strokeLinecap="round" />
        </svg>
        Menu
      </button>
      <ul id="nav-list">
        {MENU.map((g) => {
          const on = g.on(path);
          if (!g.parts) {
            return (
              <li key={g.id}>
                <Link href={g.href} className={`nav-top${on ? " on" : ""}`} onClick={close}>
                  {g.label}{g.live && <span className="live" title="Reads a live graph">Live</span>}
                </Link>
              </li>
            );
          }
          const shown = open === g.id;
          return (
            <li key={g.id} className={shown ? "open" : ""}
              onPointerEnter={(e) => { if (e.pointerType === "mouse") { hovered.current = true; setOpen(g.id); } }}
              onPointerLeave={(e) => { if (e.pointerType === "mouse") { hovered.current = false; setOpen(null); } }}>
              <button type="button" className={`nav-top${on ? " on" : ""}`} aria-expanded={shown}
                onClick={() => {
                  if (shown && hovered.current) { hovered.current = false; return; }
                  setOpen(shown ? null : g.id);
                }}>
                {g.label}<Chevron />
              </button>
              <Panel g={g} path={path} done={close} />
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
