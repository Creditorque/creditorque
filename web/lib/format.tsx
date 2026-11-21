// Display helpers. They format numbers read from the data; they never derive new statistics.
import type { ReactNode } from "react";

export const isNum = (v: unknown): v is number => typeof v === "number" && !Number.isNaN(v);
export const fmt = (v: unknown, d = 2): string =>
  v === null || v === undefined || v === "" ? "—" : isNum(v) ? v.toFixed(d) : String(v);
export const pct = (v: unknown, d = 0): string => (isNum(v) ? `${(100 * v).toFixed(d)} %` : "—");
export const num = (v: unknown): string => (isNum(v) ? v.toLocaleString("en-US") : fmt(v));
export const when = (ts: string): string =>
  /^\d{8}T\d{4}/.test(ts) ? `${ts.slice(0, 4)}-${ts.slice(4, 6)}-${ts.slice(6, 8)} ${ts.slice(9, 11)}:${ts.slice(11, 13)}` : ts;

export function Signed({ v, d = 2 }: { v: unknown; d?: number }) {
  return isNum(v) ? <span className={v < 0 ? "neg" : "pos"}>{v.toFixed(d)}</span> : <>{fmt(v, d)}</>;
}

export function Chip({ cls, children }: { cls: string; children: ReactNode }) {
  return <span className={`chip c-${cls}`}>{children}</span>;
}
