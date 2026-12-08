import Link from "next/link";
import { site } from "@/lib/data";
import { Flywheel } from "@/components/Flywheel";
import { Icon } from "@/components/Icon";

// Home page, for PMs, quant researchers and leadership (ADR-0049): what the platform gives each, the
// loop in five lines, the proof on a simulated market, and where to try it. Everything longer
// lives on the capability pages, the Evidence pages or the Appendix.
const LOOP: [string, string, string, string, string][] = [
  ["knowledge", "Know", "Context Engine", "/capabilities/knowledge/", "Keeps every fact with its source and the day it became public, and turns what PMs tell the team into rules it can run."],
  ["signals", "Signal", "Signal Forge", "/capabilities/signals/", "Turns bond prices, filings and news into forecasts, such as the chance of a downgrade."],
  ["studio", "Test", "Agent Studio", "/capabilities/studio/", "Agents propose ideas; an independent referee, the Evaluator, approves few of them."],
  ["credit", "Invest", "Systematic Credit", "/capabilities/credit/", "Trades only approved ideas, after costs and within limits the PM signs off."],
  ["learn", "Learn", "Outcomes", "", "Checks what happened and feeds it back, so the next turn starts further ahead."],
];

export default function Home() {
  const A = site().flywheel?.acceptance;
  return (
    <>
      <section className="brief-head">
        <span className="label">AI for credit research</span>
        <h1>One research loop that turns what a credit team knows into tested, traded ideas</h1>
        <p className="lede">The AI team runs the loop: it takes in, files and digests what people know, and keeps making that easier for them.</p>
        <ul className="home-why">
          <li><b>Portfolio managers:</b> say what they know in their own words; get back every fact on a name with its source, an alert when the reason for a position stops holding, and their rules of thumb tested before they move the book.</li>
          <li><b>Quant researchers:</b> data as it was known on each day, and one referee for every idea, from people or agents, that counts every attempt, failures included.</li>
          <li><b>Leadership:</b> one record of what was tried, what held and what it earned after costs, inside limits set in advance.</li>
        </ul>
      </section>

      <section className="panel">
        <div className="panel-head"><div><span className="label">How it works</span><h2>One loop, five steps</h2></div></div>
        <div className="fw-wrap home-fw">
          <Flywheel id="fw-home" label="The loop: Know, Signal, Test, Invest, Learn, then back to Know"
            stages={LOOP.map(([k, title, sub, href]) => ({
              icon: ({ knowledge: "book", signals: "activity", studio: "bot", credit: "briefcase", learn: "refresh" } as const)[k as "knowledge"],
              title, sub, k, href: href || undefined,
            }))}
            arcs={["facts", "forecasts", "approved ideas", "trades", "outcomes"]}
            hub={<><span className="fw-hub-ico"><Icon name="users" size={20} /></span><b>AI team</b><span>runs the loop; PMs and others bring views and questions</span></>} />
          <ol className="fw-list home-loop">{LOOP.map(([k, h, cap, href, d], i) => (
            <li key={h} className={`k-${k}`}>
              <span className="fw-n">{i + 1}</span>
              <span><b>{h}</b> {href ? <Link className="ax-role fw-cap" href={href}>{cap}</Link> : <span className="ax-role fw-cap">{cap}</span>}<span className="fw-d">{d}</span></span>
            </li>
          ))}</ol>
        </div>
      </section>

      {A && (
        <section className="panel">
          <div className="panel-head">
            <div><span className="label">Proof on a simulated market</span><h2>{Object.values(A.conditions).every(Boolean) ? "The whole loop runs and passes its tests" : "The whole loop runs; some of its tests fail"}</h2></div>
            <Link href="/flywheel/" className="cap-more">Prototype results <Icon name="arrow" size={14} /></Link>
          </div>
          <p>We built a simulated credit market where the true causes of downgrades are known, then ran the loop on {A.seeds} of them.</p>
          <div className="tiles">
            <div className="tile"><div className="n">{Object.values(A.conditions).filter(Boolean).length} of {Object.keys(A.conditions).length}</div><div className="small muted">tests passed, each bar set before the run</div></div>
            <div className="tile"><div className="n">{A.factor_passed} / {A.seeds}</div><div className="small muted">markets where it found the real cause</div></div>
            <div className="tile"><div className="n">{A.null_seeds_with_a_pass} / {A.seeds}</div><div className="small muted">false finds in markets with no cause</div></div>
            <div className="tile"><div className="n">{A.cause_stops_seeds_with_factor_suspended} / {A.seeds}</div><div className="small muted">withdrew a signal after its cause stopped</div></div>
          </div>
          <p className="small muted"><b>What it does not show:</b> the market is simulated and the PM and agents are scripts. It shows the machine is built correctly, not that a strategy makes money on real bonds.</p>
        </section>
      )}

      <section className="panel home-try">
        <div><span className="label">Try it</span><h2>Context Engine, live</h2>
          <p>Search a year of simulated bond-market news, follow an issuer&apos;s ratings and lenders, and play the timeline to see what was known on each day.</p></div>
        <Link href="/context/" className="btn-cta">Open the live Context Engine <Icon name="arrow" size={14} /></Link>
      </section>
    </>
  );
}
