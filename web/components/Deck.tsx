"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { Icon } from "@/components/Icon";

// The slides (ADR-0053): read as a scrolling page, or presented one at a time full screen.
// Present: arrows, Page Up/Down, space or a click move; Home and End jump; Escape leaves.
// The PDF is printed from this page by `make deck` and served as a static file.
export function Deck({ pdf, children }: { pdf: string; children: React.ReactNode }) {
  const box = useRef<HTMLDivElement>(null);
  const [on, setOn] = useState(false);
  const [cur, setCur] = useState(0);
  const slides = () => Array.from(box.current?.querySelectorAll<HTMLElement>(".slide") ?? []);

  const show = useCallback((i: number) => {
    const s = slides();
    const k = Math.max(0, Math.min(s.length - 1, i));
    s.forEach((el, j) => el.classList.toggle("on", j === k));
    setCur(k);
  }, []);

  const start = () => {
    // Start at the slide the reader is looking at.
    const s = slides();
    const k = Math.max(0, s.findIndex((el) => el.getBoundingClientRect().bottom > 80));
    document.documentElement.classList.add("deck-present");
    setOn(true);
    show(k);
    box.current?.requestFullscreen?.().catch(() => {});
  };

  const stop = useCallback(() => {
    document.documentElement.classList.remove("deck-present");
    setOn(false);
    if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
    slides()[cur]?.scrollIntoView({ block: "center" });
  }, [cur]);

  useEffect(() => {
    if (!on) return;
    const key = (e: KeyboardEvent) => {
      if (["ArrowRight", "ArrowDown", "PageDown", " "].includes(e.key)) { e.preventDefault(); show(cur + 1); }
      else if (["ArrowLeft", "ArrowUp", "PageUp"].includes(e.key)) { e.preventDefault(); show(cur - 1); }
      else if (e.key === "Home") show(0);
      else if (e.key === "End") show(slides().length - 1);
      else if (e.key === "Escape") stop();
    };
    const fs = () => { if (!document.fullscreenElement) stop(); };
    window.addEventListener("keydown", key);
    document.addEventListener("fullscreenchange", fs);
    return () => { window.removeEventListener("keydown", key); document.removeEventListener("fullscreenchange", fs); };
  }, [on, cur, show, stop]);

  useEffect(() => () => document.documentElement.classList.remove("deck-present"), []);

  const n = slides().length;
  return (
    <>
      <div className="deck-bar">
        <button type="button" className="btn-cta" onClick={start}><Icon name="arrow" size={14} /> Present</button>
        <a className="deck-pdf" href={pdf} download>Download PDF</a>
        <span className="small muted">Arrow keys move between slides; Escape leaves.</span>
      </div>
      <div className="deck" ref={box} onClick={on ? (e) => show(cur + (e.clientX < window.innerWidth / 3 ? -1 : 1)) : undefined}>
        {children}
        {on && (
          <div className="deck-ctl" onClick={(e) => e.stopPropagation()}>
            <button type="button" onClick={() => show(cur - 1)} aria-label="Previous slide">‹</button>
            <span>{cur + 1} / {n}</span>
            <button type="button" onClick={() => show(cur + 1)} aria-label="Next slide">›</button>
            <button type="button" onClick={stop} aria-label="Leave the presentation">✕</button>
          </div>
        )}
      </div>
    </>
  );
}
