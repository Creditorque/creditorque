import Link from "next/link";
import { site, type Finding } from "@/lib/data";
import { Chip } from "@/lib/format";
import { Icon } from "@/components/Icon";
import { CapTabs } from "@/components/CapTabs";

export const metadata = { title: "What we learned" };

// What the build taught, told once for everyone and then split by who acts on it: leadership,
// engineering and the AI team. Each takeaway is a claim, what we do about it, and the
// findings it rests on (docs/findings.toml), folded so the page stays short.
type Lesson = { h: string; d: string; so: string; f: string[] };

const SHARED: Lesson[] = [
  { h: "Costs decide a credit idea before the signal does",
    d: "A forecast that ranked names well gave most of its value back in trading under a simple rule.",
    so: "Every idea is judged on what it earns after trading costs.", f: ["F20", "F82", "F84"] },
  { h: "Evidence is counted in time periods, not in rows or names",
    d: "Hundreds of issuers on one date are one observation; three periods could not prove a cause that thirteen could.",
    so: "Pilots are sized by the number of independent periods they cover.", f: ["F80", "F83", "F96"] },
  { h: "A rule fixed before the run makes a miss a clean answer",
    d: "Bars written down first turned disappointing results into clear ones, instead of a search for a setting that passes.",
    so: "One referee, rules set in advance, and every attempt counted, failures included.", f: ["F13", "F22", "F78"] },
  { h: "“When was it known” is the property that matters most in the data",
    d: "Several bugs let later information leak into earlier decisions or views, and each was found only by a dedicated check.",
    so: "Every fact keeps the moment it became public, and every view obeys the chosen date.", f: ["F65", "F100", "F47"] },
  { h: "Agents can propose; they have not yet shown they can discover",
    d: "An agent’s family of ideas passed more easily, but the field names gave the answer away.",
    so: "Agents supply judgement, code supplies the discipline, and agents are judged only on years they have not read.", f: ["F81", "F62", "F36"] },
];

const ROLES: { id: string; label: string; note: string; lede: string; items: Lesson[] }[] = [
  { id: "leadership", label: "Leadership", note: "What to fund and how to judge it",
    lede: "What changes how a pilot is scoped, funded and judged.",
    items: [
      { h: "Judge ideas on after-cost return, not on forecast accuracy",
        d: "In credit, turnover and trading costs settled the result before any factor did, on public data and on the simulated market alike.",
        so: "Ask for after-cost return and turnover beside every accuracy number.", f: ["F20", "F75", "F82"] },
      { h: "Most ideas fail, and that record is part of what you buy",
        d: "More than a third of the ideas failed or were caught by a check; each is kept with its reason.",
        so: "Read the failure count as a sign the referee works, not that the team does.", f: ["F22", "F78", "F76"] },
      { h: "Proof takes calendar time; more names do not buy it",
        d: "A ten-year simulated market held three or four independent test periods, too few for any discovery.",
        so: "Set a pilot’s length from the number of periods it needs before it starts.", f: ["F79", "F80", "F83"] },
      { h: "Simulated proof shows the machine works, not that it makes money",
        d: "The loop passes its tests on a market where the true cause is known; real bonds are the next test.",
        so: "Treat the prototype as a check on the process; fund the real-data step as the test of value.", f: ["F73", "F77", "F51"] },
      { h: "Limits and stop rules have a price and a payoff; decide both in advance",
        d: "A concentration limit cost return where the bet was right; a stop rule ended trading on a cause that had gone.",
        so: "Sign off limits before a run, and read their cost in the same report as their benefit.", f: ["F97", "F87", "F99"] },
    ] },
  { id: "engineering", label: "Engineering", note: "Data, systems and checks",
    lede: "What the build taught about data, code and the checks around them.",
    items: [
      { h: "Time belongs to the text, not to the fact",
        d: "Filter by when a statement was published, and make every field shown (totals, sources, end dates) obey the same date.",
        so: "Store a publication time on every record and test views against an as-of date.", f: ["F100", "F103", "F37"] },
      { h: "A missing value has no timestamp, and a default is a position",
        d: "Look-ahead checks could not see a leak carried by missingness; “missing = worst” quietly built a short book.",
        so: "Review where gaps come from, and state every default for missing data as a decision.", f: ["F47", "F19", "F12"] },
      { h: "Refactor by demanding identical output",
        d: "Moving responsibilities while every number had to reproduce left only one way to be right.",
        so: "Move code first, add ideas after, and diff the outputs.", f: ["F88", "F92"] },
      { h: "Libraries and hosted tiers hide state and limits",
        d: "A convenience call kept module-level state across concurrent requests; a hosted store refused one large write a local one took.",
        so: "Pass your own state, and bound the size of each write, not only the total.", f: ["F101", "F106", "F105"] },
      { h: "A check that fails is working; never bypass it",
        d: "Reviews keyed to the exact staged change, and one source for each rule, stopped fixes and copies from drifting.",
        so: "Fix the input, not the check; derive a rule stated twice from one place.", f: ["F02", "F66", "F03"] },
    ] },
  { id: "ai", label: "AI team", note: "Models, agents and intake",
    lede: "What the build taught about language models, agents and turning what people know into tested rules.",
    items: [
      { h: "Turn prompt rules into mechanical checks",
        d: "Prompt fixes traded one error for another; checking that each value and date appears in its quote did not.",
        so: "Every extracted fact carries its source quote, and code checks it.", f: ["F26", "F29", "F28"] },
      { h: "Choose the model on a labelled sample first",
        d: "The cheapest classifier was also the most accurate; choosing it first turned a seven-hour job into a few minutes and $0.38.",
        so: "Label a small set, score candidates on it, then run at scale.", f: ["F42", "F43", "F44"] },
      { h: "Labels are measurements, and so is masking",
        d: "Precision rested on machine labellers; hidden names and years still let the model tell whom it was reading.",
        so: "Use labellers who did not tune the prompt, report the floor, and test that masking hides what it claims.", f: ["F27", "F31", "F36", "F40"] },
      { h: "Register an agent team before it runs",
        d: "When the Evaluator registers every team, the trial count cannot depend on which agents were picked.",
        so: "A team is a list of names that can be refused before it runs; every trial is logged.", f: ["F95", "F62", "F81"] },
      { h: "What a PM knows goes through the same examiner as a signal",
        d: "A PM’s rule of thumb, filed as data, was tested where it speaks, traded only after a verdict and graded afterwards.",
        so: "The AI team takes in and files what people know, and makes that intake easy; the referee decides what is used.", f: ["F90", "F58", "F59"] },
    ] },
];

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
