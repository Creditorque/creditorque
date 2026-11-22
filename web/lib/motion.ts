/* Scroll ruler helper. Returns a cleanup function; all styling lives in app/motion.css. */

/** Fixed left scroll ruler: minor ticks every 8px, major every 64px, a dot tracking progress.
 *  Uses the CSS scroll timeline when available, else one rAF-throttled scroll listener. */
export function mountRuler(parent: HTMLElement = document.body): () => void {
  const root = document.createElement("div");
  root.className = "m-ruler";
  root.setAttribute("aria-hidden", "true");
  root.innerHTML =
    '<svg viewBox="0 0 64 12800" preserveAspectRatio="xMinYMin slice" focusable="false">' +
    '<line x1="57" y1="0" x2="57" y2="12800" stroke="currentColor" stroke-width="6" stroke-dasharray="1 7" opacity=".5"/>' +
    '<line x1="54" y1="0" x2="54" y2="12800" stroke="currentColor" stroke-width="12" stroke-dasharray="1 63"/>' +
    "</svg><div class=\"m-ruler-dot\"></div>";
  parent.appendChild(root);
  const dot = root.querySelector<HTMLElement>(".m-ruler-dot")!;

  if (CSS.supports?.("animation-timeline: scroll()")) {
    root.setAttribute("data-css-driven", "");
    return () => root.remove();
  }
  let raf = 0;
  const update = () => {
    raf = 0;
    const max = document.documentElement.scrollHeight - innerHeight;
    const p = max > 0 ? scrollY / max : 0;
    dot.style.transform = `translate3d(0, ${(p * (innerHeight - 14)).toFixed(1)}px, 0)`;
  };
  const onScroll = () => { if (!raf) raf = requestAnimationFrame(update); };
  addEventListener("scroll", onScroll, { passive: true });
  addEventListener("resize", onScroll, { passive: true });
  update();
  return () => {
    removeEventListener("scroll", onScroll);
    removeEventListener("resize", onScroll);
    cancelAnimationFrame(raf);
    root.remove();
  };
}
