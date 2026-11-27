import Link from "next/link";
import { site } from "@/lib/data";
import { num } from "@/lib/format";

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
  { k: "studio", verb: "Explore", name: "Autonomous Agent Studio",
    built: "An agent proposes ideas; the Evaluator, a referee the proposer cannot overrule, judges every one.",
    pages: [["/notebook/p5/", "Research Agent", "Thirty LLM hypotheses, every one counted and judged."],
      ["/notebook/p2/", "Evaluator", "The referee catching planted flaws."]] },
  { k: "credit", verb: "Invest", name: "Systematic Credit",
    built: "Factor strategies on real and modelled bond returns, with trading costs on by default. None passed the Evaluator.",
    pages: [["/notebook/p1/", "Systematic Credit results", "Factor strategies, gross and net of trading costs."]] },
  { k: "learn", verb: "Learn", name: "Outcomes",
    built: "Decisions recorded and their outcomes fed back to the Knowledge Engine. So far this runs only inside the flywheel prototype.",
    pages: [["/notebook/flywheel/", "Flywheel prototype", "Outcomes reach the next decisions on time, never early."]] },
];

const RECORD: Ref[] = [
  ["/notebook/journey/", "Journey", "What worked and what did not, idea by idea."],
  ["/notebook/trials/", "Trials", "Every idea judged by the Evaluator, with its verdict."],
  ["/notebook/progress/", "Progress", "What the platform could do at each release."],
  ["/notebook/journal/", "Journal", "How the build evolved, step by step."],
  ["/notebook/decisions/", "Decisions", "Choices with real alternatives, and why."],
];

const FLYWHEEL_CMD = "uv run python -m flywheel.run --seeds 20 --accept --rings all";

export const metadata = { title: "Lab Notebook" };

function Page({ r }: { r: Ref }) {
  return <Link className="card nb" href={r[0]}><b>{r[1]} →</b><span className="small muted">{r[2]}</span></Link>;
}

export default function Notebook() {
  const S = site(), oc = S.finding_counts, vc = S.verdict_counts, A = S.flywheel?.acceptance;
  const bars = A ? Object.values(A.conditions) : [];
  return (
    <>
      <section>
        <span className="label">Lab Notebook</span>
        <h1>The evidence behind the capabilities</h1>
        <p className="lede">Technical pages for readers who want the statistics, every trial and the full record of the
          build. They follow the platform flywheel: the whole loop first, then one stage at a time, then the record.</p>
        <div className="tiles">
          <div className="tile"><div className="n">{num(S.trials.length)}</div><div className="small muted">ideas judged ({num(vc.REJECT || 0)} rejected, {num(vc.PASS || 0)} passed)</div></div>
          <div className="tile"><div className="n">{num(S.findings.length)}</div><div className="small muted">lessons recorded</div></div>
          <div className="tile"><div className="n">{num((oc.failed || 0) + (oc.mixed || 0))}</div><div className="small muted">failed or mixed, kept on record</div></div>
          <div className="tile"><div className="n">{num(oc.caught || 0)}</div><div className="small muted">mistakes caught by checks</div></div>
        </div>
      </section>

      <section>
        <h2>1. The whole loop</h2>
        <div className="nb-loop">
          <div>
            <h3>Flywheel prototype</h3>
            <p className="small muted">All five stages run as one closed loop on a simulated credit market where the
              true cause is known, so each claim can be checked against it.
              {A && <> {bars.filter(Boolean).length} of {bars.length} acceptance conditions met, each bar set before the run.</>}</p>
          </div>
          <div className="nb-pages">
            <Page r={["/notebook/flywheel/", "Results", "The acceptance run, condition by condition and seed by seed."]} />
            <Page r={["/flywheel/", "How it works", "Each stage in one sentence and one chart."]} />
            <Page r={["/flywheel/detail/", "How it works, in detail", "The steps inside each stage, the PM, the teams and every limit."]} />
          </div>
        </div>
      </section>

      <section>
        <h2>2. Stage by stage</h2>
        <ol className="nb-stages">{STAGES.map((s, i) => (
          <li key={s.k} className={`k-${s.k}`}>
            <div className="nb-stage-head">
              <span className="fw-n">{i + 1}</span>
              <div><span className="ax-role">Stage {i + 1} · {s.verb}</span><h3>{s.name}</h3></div>
            </div>
            <p className="small">{s.built}</p>
            <div className="nb-pages">{s.pages.map((r) => <Page key={r[0]} r={r} />)}</div>
          </li>
        ))}</ol>
      </section>

      <section>
        <h2>3. The record of the build</h2>
        <div className="grid">{RECORD.map((r) => <Page key={r[0]} r={r} />)}</div>
      </section>

      <section>
        <details>
          <summary><span className="caret">▸</span> <b>Reproduce commands</b> <span className="small muted">one per module</span></summary>
          <div style={{ marginTop: 10, overflowX: "auto" }}>
            <table>
              <thead><tr><th>Module</th><th>Command</th></tr></thead>
              <tbody>
                <tr><td>Flywheel prototype</td><td><code>{FLYWHEEL_CMD}</code></td></tr>
                {S.modules.filter((m) => m.reproduce).map((m) => <tr key={m.id}><td>{m.name}</td><td><code>{m.reproduce}</code></td></tr>)}
              </tbody>
            </table>
          </div>
        </details>
      </section>
    </>
  );
}
