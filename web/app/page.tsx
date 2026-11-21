import Link from "next/link";
import { site } from "@/lib/data";
import { capabilities, evidence, type Capability } from "@/lib/capabilities";
import { Chip } from "@/lib/format";

function CapLink({ c, cls = "node" }: { c: Capability; cls?: string }) {
  return (
    <Link className={cls} href={`/capabilities/${c.id}/`}>
      <span className="no">{c.n}</span><b>{c.name}</b><span>{c.sub} · {c.gets}</span>
    </Link>
  );
}

function Rules() {
  return (
    <div className="rules">
      <span className="label">Design rules</span>
      <b>Every output sourced.</b><b>Every capability evaluated.</b>
      <b>Every risk named with its control.</b><b>Every action approved by a person.</b>
    </div>
  );
}

export default function Overview() {
  const S = site();
  const C = capabilities(S);
  const by = Object.fromEntries(C.map((c) => [c.id, c]));
  return (
    <>
      <section className="hero">
        <span className="label">Credit Research Lab</span>
        <h1>Agents do the reading and the testing. People make the calls.</h1>
        <p className="lede">
          Four capabilities for credit research. Agents read filings, forge signals and test ideas; by
          design, nothing reaches a portfolio until it passes evaluation and a person approves. What
          runs today are prototypes on public data that prove each piece; each page says what is built
          and what is planned.
        </p>
        <Rules />
      </section>

      <section>
        <span className="label">How the capabilities fit</span>
        <h2>One entry point, two engines, one outlet</h2>
        <div className="map">
          <div className="pm"><b>Portfolio manager</b><span>asks questions, approves what ships</span></div>
          <div className="arrow">▼ tasks &nbsp;·&nbsp; ▲ results that passed, with sources</div>
          <div className="row2">
            <CapLink c={by.studio} cls="wall" />
            <div className="arrow side">passed<br />signals →</div>
            <CapLink c={by.credit} />
          </div>
          <div className="arrow">▲ agents call the engines as tools</div>
          <div className="row3"><CapLink c={by.knowledge} /><CapLink c={by.signals} /></div>
          <div className="arrow">▲</div>
          <div className="base">
            <b>Inputs, not capabilities</b>
            <span>Vendor data (bought; public data stands in here) · filings and news · the PM&apos;s know-how</span>
          </div>
        </div>
      </section>

      <section>
        <span className="label">Capabilities</span>
        <h2>What each one delivers, how we check it, what could go wrong</h2>
        <div className="caps">
          {C.map((c) => (
            <Link key={c.id} className="caprow" href={`/capabilities/${c.id}/`}>
              <span className="no">{c.n}</span>
              <div className="cn"><b>{c.name}</b><span>{c.role} · {c.sub}</span></div>
              <div className="cv">
                <span className="tag">{c.tagline}</span>
                <span className="er"><i>Evaluated by</i> {c.evalTag} <i>Key risk</i> {c.riskTag}</span>
              </div>
              <div className="cp"><span className="proof">{c.proof}</span><Chip cls={c.status[0]}>{c.status[1]}</Chip></div>
            </Link>
          ))}
        </div>
      </section>

      <section>
        <span className="label">Roadmap</span>
        <h2>From prototype to the PM&apos;s desk</h2>
        <div className="road">
          <div className="stage on"><span className="label">Stage 1 · now</span><b>Prototype</b>
            <span>Both engines, the Evaluator and the portfolio machinery run end to end on public data. {evidence(S).trials} ideas judged, failures published.</span></div>
          <div className="stage"><span className="label">Stage 2</span><b>Pilot</b>
            <span>Vendor data and the team&apos;s coverage list. Holdings monitoring and issuer briefs from the Knowledge Engine; one PM workflow distilled into a skill; first agents in the Studio. Measure review time and alert precision.</span></div>
          <div className="stage"><span className="label">Stage 3</span><b>Production</b>
            <span>The Studio as the team&apos;s daily entry point: agents on request and overnight, every result evaluated, every deployment approved.</span></div>
        </div>
        <p className="small muted">Want the details? The <Link href="/notebook/">Lab Notebook</Link> holds every trial, result, decision and lesson.</p>
      </section>
    </>
  );
}
