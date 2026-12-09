"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";

// The menu (ADR-0049, ADR-0053): four places for a PM or a team lead; Slides is the gist in one page. The brand link goes home. Notes
// appear only where a name alone does not say what the page is.
type Item = { href: string; label: string; note?: string };
type Part = { title?: string; items: Item[] };
type Group = { id: string; label: string; href: string; live?: boolean; on: (p: string) => boolean; parts?: Part[] };

const APPENDIX = /^\/(appendix|flywheel\/detail|notebook\/(trials|journal|decisions|progress|flywheel))/;

const MENU: Group[] = [
  { id: "capabilities", label: "Capabilities", href: "/capabilities/knowledge/", on: (p) => p.startsWith("/capabilities"),
    parts: [{ items: [
      { href: "/capabilities/knowledge/", label: "Context Engine", note: "How it works and what was tested" },
      { href: "/capabilities/signals/", label: "Signal Forge", note: "Forecasts of credit events" },
      { href: "/capabilities/studio/", label: "Agent Studio", note: "Ideas tested by one referee" },
      { href: "/capabilities/credit/", label: "Systematic Credit", note: "Trading within costs and limits" },
    ] }] },
  { id: "context", label: "Context Engine", href: "/context/", live: true, on: (p) => p.startsWith("/context") },
  { id: "deck", label: "Slides", href: "/deck/", on: (p) => p.startsWith("/deck") },
  { id: "evidence", label: "Evidence", href: "/flywheel/",
    on: (p) => p.startsWith("/lessons") || p.startsWith("/flywheel") || p.startsWith("/notebook") || p.startsWith("/appendix"),
    parts: [
      { items: [
        { href: "/lessons/", label: "What we learned", note: "Takeaways for leadership, engineering and the AI team" },
        { href: "/flywheel/", label: "Prototype results" },
        { href: "/notebook/", label: "Module results" },
        { href: "/notebook/journey/", label: "What worked, what did not" },
      ] },
      { items: [{ href: "/appendix/", label: "Appendix", note: "Full detail and the record of the build" }] },
    ] },
];

// A page of the appendix marks the Appendix item, and a module page (p1-p5) marks Module results,
// since those index pages list them.
const here = (href: string, path: string) =>
  path === href || (href === "/appendix/" && APPENDIX.test(path)) || (href === "/notebook/" && /^\/notebook\/p\d\//.test(path));

function Chevron() {
  return (
    <svg width="10" height="10" viewBox="0 0 10 10" aria-hidden="true" className="chev">
      <path d="M2 3.5 5 6.5 8 3.5" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

function Panel({ g, path, done }: { g: Group; path: string; done: () => void }) {
  return (
    <div className="nav-panel">
      {g.parts?.map((p, i) => (
        <div key={i} className="nav-part">
          {p.title && <span className="label">{p.title}</span>}
          {p.items.map((it) => (
            <Link key={it.href} href={it.href} className={here(it.href, path) ? "here" : ""}
              aria-current={path === it.href ? "page" : undefined} onClick={done}>
              <b>{it.label}</b>{it.note && <span>{it.note}</span>}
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
