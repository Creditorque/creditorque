import Link from "next/link";

type Ref = [href: string, title: string, what: string];

// One row per stage of the platform flywheel, in loop order: the component, its verb, what was
// built for it and the pages that hold the evidence.
const STAGES: { k: string; verb: string; name: string; built: string; pages: Ref[] }[] = [
  { k: "knowledge", verb: "Know", name: "Knowledge Engine",
    built: "Facts extracted from public filings, each with its source span, and alerts when a stored premise breaks. In the replay the alerts did not single out the issuer in trouble.",
    pages: [["/notebook/p4/", "Knowledge Engine results", "Extraction counts, precision and a replay of the alerts."]] },
  { k: "signals", verb: "Signal", name: "Signal Forge",
    built: "Calibrated probabilities that an issuer calls, tenders or redeems a bond.",
    pages: [["/notebook/p3/", "Signal Forge results", "Skill, calibration and diagnostics of the first signal family."]] },
  { k: "studio", verb: "Test", name: "Agent Studio",
    built: "An agent proposes ideas; the Evaluator, a referee the proposer cannot overrule, judges every one.",
    pages: [["/notebook/p5/", "Research Agent", "Thirty hypotheses from a language model, every one counted and judged."],
      ["/notebook/p2/", "Evaluator", "The referee catching planted flaws."]] },
  { k: "credit", verb: "Invest", name: "Systematic Credit",
    built: "Factor strategies on real and modelled bond returns, with trading costs on by default. None passed the Evaluator.",
    pages: [["/notebook/p1/", "Systematic Credit results", "Factor strategies, gross and net of trading costs."]] },
  { k: "learn", verb: "Learn", name: "Outcomes",
    built: "Decisions recorded and their outcomes fed back to the Knowledge Engine. So far this runs only inside the flywheel prototype.",
    pages: [["/flywheel/", "Prototype results", "Outcomes reach the next decisions on time, never early."]] },
];

export const metadata = { title: "Module results" };

function Page({ r }: { r: Ref }) {
  return <Link className="card nb" href={r[0]}><b>{r[1]} →</b><span className="small muted">{r[2]}</span></Link>;
}

// Evidence · Module results (ADR-0049): what was built for each step of the loop on public data,
// and the page that holds its numbers. The record of the build and the reproduce commands are in
// the appendix.
export default function ModuleResults() {
  return (
    <>
      <section>
        <span className="label">Evidence · module results</span>
        <h1>What each step does on public data</h1>
        <p className="lede">The first four steps were each built as a module on public filings and bond data, and judged
          by the same referee. One page per module, with its numbers and its limits.</p>
      </section>

      <section>
        <ol className="nb-stages">{STAGES.map((s, i) => (
          <li key={s.k} className={`k-${s.k}`}>
            <div className="nb-stage-head">
              <span className="fw-n">{i + 1}</span>
              <div><span className="ax-role">Step {i + 1} · {s.verb}</span><h3>{s.name}</h3></div>
            </div>
            <p className="small">{s.built}</p>
            <div className="nb-pages">{s.pages.map((r) => <Page key={r[0]} r={r} />)}</div>
          </li>
        ))}</ol>
      </section>

      <p className="small muted">Every trial, the journal, the decisions and the commands to reproduce each result are in the <Link href="/appendix/">appendix</Link>.</p>
    </>
  );
}
