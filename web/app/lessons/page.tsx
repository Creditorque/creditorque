import Link from "next/link";
import { site, type Finding } from "@/lib/data";
import { Chip } from "@/lib/format";
import { Icon } from "@/components/Icon";
import { CapTabs } from "@/components/CapTabs";
import { SHARED, ROLES, type Lesson } from "@/lib/lessons";

export const metadata = { title: "What we learned" };

function Evidence({ ids, by }: { ids: string[]; by: Map<string, Finding> }) {
  const fs = ids.map((id) => {
    const f = by.get(id);
    if (!f) throw new Error(`lessons: unknown finding ${id}`); // a renumbered finding fails the build
    return f;
  });
  return (
    <details className="ls-ev">
      <summary>Based on {fs.length} findings</summary>
      <ul>{fs.map((f) => (
        <li key={f.id}><Chip cls={f.outcome}>{f.outcome}</Chip> <span className="mono small">{f.id}</span> {f.gist}</li>
      ))}</ul>
    </details>
  );
}

function List({ items, by }: { items: Lesson[]; by: Map<string, Finding> }) {
  return (
    <ol className="ls-list">{items.map((l) => (
      <li key={l.h} className="card">
        <h3>{l.h}</h3>
        <p>{l.d}</p>
        <p className="ls-so"><Icon name="arrow" size={14} /><span>{l.so}</span></p>
        <Evidence ids={l.f} by={by} />
      </li>
    ))}</ol>
  );
}

export default function Lessons() {
  const S = site();
  const by = new Map(S.findings.map((f) => [f.id, f]));
  const n = (k: string) => S.findings.filter((f) => f.outcome === k).length;
  return (
    <>
      <section className="brief-head">
        <span className="label">Evidence · what we learned</span>
        <h1>What we learned, and what it means for each team</h1>
        <p className="lede">{S.findings.length} ideas were tried and recorded: {n("worked")} worked, {n("mixed")} were
          mixed, {n("failed")} failed and {n("caught")} were caught by a check before they misled anyone. These are the
          lessons that held across them.</p>
      </section>

      <section>
        <h2>Five lessons for everyone</h2>
        <List items={SHARED} by={by} />
      </section>

      <section>
        <h2>By role</h2>
        <CapTabs label="Takeaways by role" tabs={ROLES.map((r) => ({
          id: r.id, label: r.label, note: r.note,
          body: <><p className="muted">{r.lede}</p><List items={r.items} by={by} /></>,
        }))} />
      </section>

      <p className="small">Every finding, with filters: <Link href="/notebook/journey/">What worked, what did not →</Link> ·
        the full narrative: <Link href="/notebook/journal/">Journal →</Link></p>
    </>
  );
}
