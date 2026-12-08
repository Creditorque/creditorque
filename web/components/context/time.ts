// Time on the page. A date means the end of that day, UTC, as on the backend (app.py,
// as_of_time): everything published that day counts. Times arrive as ISO strings.
import type { Day, GraphEdge } from "./api";

export const DAY_MS = 86_400_000;
export const FRESH_MS = 10 * DAY_MS; // while the timeline plays, facts this new stand out

export const ms = (iso: string) => Date.parse(iso);
export const endOfDay = (day: string) => ms(`${day}T23:59:59.999Z`);
export const dayOf = (t: number) => new Date(t).toISOString().slice(0, 10);
export const short = (iso: string) =>
  new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });

/** Known by `at` (null: now): its first text was published by then. */
export const known = (e: GraphEdge, at: number | null) => at === null || (!!e.known_at && ms(e.known_at) <= at);

/** Ended as of `at`: the text that ended it was published by then (now: any end on record). */
export const ended = (e: GraphEdge, at: number | null) =>
  at === null ? !!e.invalid_at : !!e.ended_known_at && ms(e.ended_known_at) <= at;

/** Totals as of a date, summed from what became known each day. */
export function totalsAt(days: Day[], at: number | null) {
  const out = { texts: 0, entities: 0, facts: 0, ended: 0 };
  for (const d of days) {
    if (at !== null && endOfDay(d.day) > at) break;
    out.texts += d.texts;
    out.entities += d.entities;
    out.facts += d.facts;
    out.ended += d.ended;
  }
  return out;
}

/** Texts per week (weeks start on Monday, UTC), from the first day on record to the last. */
export function weeks(days: Day[]) {
  if (!days.length) return [];
  const monday = (t: number) => t - ((new Date(t).getUTCDay() + 6) % 7) * DAY_MS;
  const start = monday(ms(`${days[0].day}T00:00:00Z`));
  const end = ms(`${days[days.length - 1].day}T00:00:00Z`);
  const out: { start: number; texts: number }[] = [];
  for (let t = start; t <= end; t += 7 * DAY_MS) out.push({ start: t, texts: 0 });
  for (const d of days) out[Math.floor((ms(`${d.day}T00:00:00Z`) - start) / (7 * DAY_MS))].texts += d.texts;
  return out;
}
