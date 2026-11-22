import Link from "next/link";
import { site } from "@/lib/data";
import { num } from "@/lib/format";
import { FindingCard, ModuleCard } from "@/components/cards";

const PAGES: [string, string, string][] = [
  ["/notebook/journey/", "Journey", "What worked and what did not, idea by idea."],
  ["/notebook/flywheel/", "Flywheel prototype", "The five stages as one closed loop on a mock world, and its acceptance test."],
  ["/notebook/progress/", "Progress", "What the platform could do at each release, and every end-to-end run."],
  ["/notebook/trials/", "Trials", "Every idea judged by the Evaluator, with its verdict."],
  ["/notebook/p1/", "Systematic Credit", "Factor strategies, gross and net of trading costs."],
  ["/notebook/p2/", "Evaluator", "The Evaluator catching planted flaws."],
  ["/notebook/p3/", "Signal Forge", "Skill, calibration and diagnostics of the first signal family."],
  ["/notebook/p4/", "Knowledge Engine", "Extraction counts, precision and a replay of the alerts."],
  ["/notebook/p5/", "Research Agent", "Thirty LLM hypotheses, every one counted and judged."],
  ["/notebook/journal/", "Journal", "How the build evolved, step by step."],
  ["/notebook/decisions/", "Decisions", "Choices with real alternatives, and why."],
];

export const metadata = { title: "Lab Notebook" };

export default function Notebook() {
  const S = site(), oc = S.finding_counts, vc = S.verdict_counts;
  return (
    <>
      <section>
        <span className="label">Lab Notebook</span>
        <h1>The evidence behind the capabilities</h1>
        <p className="lede">Technical pages for readers who want the statistics, every trial and the full record of the build.</p>
        <div className="tiles">
          <div className="tile"><div className="n">{num(S.trials.length)}</div><div className="small muted">ideas judged ({num(vc.REJECT || 0)} rejected, {num(vc.PASS || 0)} passed)</div></div>
          <div className="tile"><div className="n">{num(S.findings.length)}</div><div className="small muted">lessons recorded</div></div>
          <div className="tile"><div className="n">{num((oc.failed || 0) + (oc.mixed || 0))}</div><div className="small muted">failed or mixed, kept on record</div></div>
          <div className="tile"><div className="n">{num(oc.caught || 0)}</div><div className="small muted">mistakes caught by checks</div></div>
        </div>
      </section>
      <section><div className="grid">{PAGES.map(([h, t, d]) => (
        <Link key={h} className="card nb" href={h}><b>{t} →</b><span className="small muted">{d}</span></Link>
      ))}</div></section>
      <section><h3>Modules and reproduce commands</h3><div className="grid">{S.modules.map((m) => <ModuleCard key={m.id} m={m} />)}</div></section>
      <section><h3>Latest lessons</h3><div className="timeline">{S.findings.slice(-3).reverse().map((f) => <FindingCard key={f.id} f={f} outcomes={S.outcomes} />)}</div></section>
    </>
  );
}
