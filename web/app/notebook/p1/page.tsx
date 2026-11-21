import Link from "next/link";
import { site } from "@/lib/data";
import { Findings } from "@/components/cards";
import { Dumbbell, QuintTable } from "@/components/charts";

export const metadata = { title: "p1 Systematic credit · Credit Research Lab" };

export default function P1() {
  const S = site(), p = S.p1;
  if (!p) return <p>No p1 report yet.</p>;
  const mod = S.modules.find((m) => m.id === "p1")!;
  const bps = [...new Set(S.trials.filter((t) => t.module === "p1").map((t) => t.params.one_way_bps))].join(", ");
  return (
    <>
      <section>
        <span className="label">p1 · Systematic credit · {mod.status}</span>
        <h1>A credit factor composite has a small gross edge that costs erase</h1>
        <p className="lede">Each month, issuers are scored on value, quality, momentum and low risk
          within their sector; the best fifth is held long and the worst fifth short, at {bps} bps
          one way. Two return sources: real bond excess returns, and plan C (bond returns modelled from
          equity). All {p.table.length} trials were registered before they ran.</p>
      </section>
      <section>
        <h2>Gross vs net Sharpe, every trial</h2>
        <div className="legend"><span><i style={{ background: "var(--s-gross)" }} />Gross (before costs)</span><span><i style={{ background: "var(--s-net)" }} />Net (after {bps} bps one way)</span><span className="muted">The line between them is the cost.</span></div>
        <Dumbbell rows={p.table} />
      </section>
      <section>
        <h2>Mean return by quintile (% a year, equal weight)</h2>
        <p className="small muted" style={{ margin: 0 }}>Q5 is the best score. A working factor rises from Q1 to Q5.</p>
        <QuintTable q={p.quintiles} />
      </section>
      <section>
        <h2>Plan C as a stand-in for bond returns</h2>
        <ul className="prose">{p.proxy.map((l: string) => <li key={l}>{l}</li>)}</ul>
      </section>
      <section>
        <h2>What p1 taught</h2>
        <Findings list={S.findings.filter((f) => f.area === "p1")} outcomes={S.outcomes} />
        <p className="small muted">Source: <code>{p.source}</code> · reproduce: <code>{mod.reproduce}</code> · <Link href="/notebook/trials/">trial table</Link></p>
      </section>
    </>
  );
}
