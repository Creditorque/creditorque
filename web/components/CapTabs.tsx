"use client";
import { useEffect, useRef, useState } from "react";

// Tabs on a capability page (ADR-0051): one view at a time, so the page stays short. The open tab
// follows the address's #hash, so a link can point at the experiments or the evaluation.
export type Tab = { id: string; label: string; note: string; body: React.ReactNode };

export function CapTabs({ tabs, label = "Views of this capability" }: { tabs: Tab[]; label?: string }) {
  const [on, setOn] = useState(tabs[0].id);
  useEffect(() => {
    const read = () => {
      const h = location.hash.slice(1);
      if (tabs.some((t) => t.id === h)) setOn(h);
    };
    read();
    window.addEventListener("hashchange", read);
    return () => window.removeEventListener("hashchange", read);
  }, [tabs]);
  // Switching from further down the page starts the new tab at its top, under the sticky bar.
  const top = useRef<HTMLDivElement>(null);
  const pick = (id: string) => {
    setOn(id);
    history.replaceState(null, "", `#${id}`);
    if (top.current && top.current.getBoundingClientRect().top < 0) top.current.scrollIntoView({ block: "start" });
  };
  return (
    <div className="cap-tabs" ref={top}>
      <div className="cap-tabbar" role="tablist" aria-label={label}>
        {tabs.map((t) => (
          <button key={t.id} id={`tab-${t.id}`} type="button" role="tab" aria-selected={on === t.id}
            aria-controls={`panel-${t.id}`} onClick={() => pick(t.id)}>
            <b>{t.label}</b><small>{t.note}</small>
          </button>
        ))}
      </div>
      {tabs.map((t) => (
        <div key={t.id} id={`panel-${t.id}`} role="tabpanel" aria-labelledby={`tab-${t.id}`} hidden={on !== t.id}
          className="cap-panel">
          {t.body}
        </div>
      ))}
    </div>
  );
}
