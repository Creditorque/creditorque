import Link from "next/link";
import { site } from "@/lib/data";
import { num } from "@/lib/format";

export const metadata = { title: "Appendix" };

type Ref = [href: string, title: string, what: string];

// The appendix (ADR-0049): everything a reader who wants the full detail needs, kept out of the
// short pages. The pages keep their old addresses, so earlier links still work.
const LOOP: Ref[] = [
  ["/flywheel/detail/", "The loop, step by step", "The steps inside each stage, the PM, the agent teams and every limit."],
  ["/notebook/flywheel/", "Acceptance tests", "The prototype's tests, condition by condition and market by market."],
];
const RECORD: Ref[] = [
  ["/notebook/trials/", "Trials", "Every idea judged by the Evaluator, with its verdict."],
  ["/notebook/decisions/", "Decisions", "Choices with real alternatives, and why."],
  ["/notebook/journal/", "Journal", "How the build evolved, step by step."],
  ["/notebook/progress/", "Progress", "What the platform could do at each release."],
];
const FLYWHEEL_CMD = "uv run python -m flywheel.run --seeds 20 --accept --rings all";

function Links({ rows }: { rows: Ref[] }) {
  return <div className="appx">{rows.map(([h, t, w]) => <Link key={h} href={h}><b>{t} →</b><span>{w}</span></Link>)}</div>;
}

export default function Appendix() {
  const S = site(), oc = S.finding_counts, vc = S.verdict_counts;
  return (
    <>
      <section>
        <span className="label">Appendix</span>
        <h1>Full detail and the record of the build</h1>
        <p className="lede">For readers who want every step, every test and every trial. Nothing here is needed to follow
          the main pages.</p>
        <div className="tiles">
          <div className="tile"><div className="n">{num(S.trials.length)}</div><div className="small muted">ideas judged ({num(vc.REJECT || 0)} rejected, {num(vc.PASS || 0)} passed)</div></div>
          <div className="tile"><div className="n">{num(S.findings.length)}</div><div className="small muted">lessons recorded</div></div>
          <div className="tile"><div className="n">{num((oc.failed || 0) + (oc.mixed || 0))}</div><div className="small muted">failed or mixed, kept on record</div></div>
          <div className="tile"><div className="n">{num(oc.caught || 0)}</div><div className="small muted">mistakes caught by checks</div></div>
        </div>
      </section>

      <section>
        <h2>The prototype loop in full</h2>
        <Links rows={LOOP} />
      </section>

      <section>
        <h2>The record of the build</h2>
        <Links rows={RECORD} />
      </section>

      <section>
        <h2>Reproduce every result</h2>
        <p className="small muted">One command per module, run from the repository root.</p>
        <div className="tw"><table>
          <thead><tr><th>Module</th><th>Command</th></tr></thead>
          <tbody>
            <tr><td>Flywheel prototype</td><td><code>{FLYWHEEL_CMD}</code></td></tr>
            {S.modules.filter((m) => m.reproduce).map((m) => <tr key={m.id}><td>{m.name}</td><td><code>{m.reproduce}</code></td></tr>)}
          </tbody>
        </table></div>
      </section>
    </>
  );
}
