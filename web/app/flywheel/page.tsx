/* eslint-disable @typescript-eslint/no-explicit-any */
import Link from "next/link";
import { site } from "@/lib/data";
import { num, pct } from "@/lib/format";
import { Icon, type IconName } from "@/components/Icon";
import { PrototypeLoop, CauseBars, KnownByT, CandidateStrip, ScoreBands, TradeZones, ReturnPaths } from "@/components/FlywheelDemo";

export const metadata = { title: "How the flywheel works" };

function Stage({ id, k, n, icon, title, job, how, takes, gives, chartTitle, takeaway, children }: {
  id: string; k: string; n: string; icon: IconName; title: string; job: string; how: string[];
  takes: string; gives: string; chartTitle: string; takeaway: React.ReactNode; children: React.ReactNode;
}) {
  return (
    <section id={id} className={`panel stage k-${k}`}>
      <div className="stage-text">
        <div className="stage-head">
          <span className="ax-ico"><Icon name={icon} size={20} /></span>
          <div><span className="ax-role">{n}</span><h2>{title}</h2></div>
        </div>
        <p className="stage-job">{job}</p>
        <ul className="stage-how">{how.map((h) => <li key={h}>{h}</li>)}</ul>
        <div className="stage-io">
          <span><b>Takes in</b>{takes}</span>
          <Icon name="arrow" size={16} />
          <span><b>Hands on</b>{gives}</span>
        </div>
      </div>
      <figure className="stage-fig">
        <figcaption>{chartTitle}</figcaption>
        {children}
        <p className="stage-take">{takeaway}</p>
      </figure>
    </section>
  );
}

export default function HowItWorks() {
  const F = site().flywheel, D = F?.demo;
  if (!D) return <p>No walk-through yet: run <code>scripts/flywheel_demo.py</code> on an acceptance run.</p>;
  const A = F.acceptance, W = D.world, real = W.rate[W.factor], passed = D.explore.filter((c: any) => c.passed);
  const top = D.signal.bands[D.signal.bands.length - 1], low = D.signal.bands[0];
  const last = D.live.net.length - 1;
  return (
    <>
      <section className="brief-head">
        <span className="label">Prototype · how it works</span>
        <h1>Five stages, one loop, shown on one simulated market</h1>
        <p className="lede">The flywheel turns once per quarter. Each stage does one job and hands one thing to the next;
          the last stage feeds the first. Below is the whole loop, then each stage with one chart from a single
          simulated market, so you can see what it actually does.</p>
        <div className="pills">
          <span className="tg tg-led"><Icon name="database" size={13} />{D.issuers} issuers, {D.quarters} quarters</span>
          <span className="tg tg-sign"><Icon name="refresh" size={13} />{D.turns} turns of the loop</span>
          <span className="tg tg-check"><Icon name="shield" size={13} />{Object.values(A.conditions).filter(Boolean).length} of {Object.keys(A.conditions).length} tests passed over {A.seeds} markets</span>
        </div>
      </section>

      <section className="panel">
        <div className="panel-head">
          <div><span className="label">The overall flow</span><h2>What happens every quarter</h2></div>
          <Link href="/notebook/flywheel/" className="cap-more">See the tests <Icon name="arrow" size={14} /></Link>
        </div>
        <div className="fw-wrap">
          <PrototypeLoop issuers={D.issuers} turns={D.turns} />
          <ol className="fw-list">
            {([["knowledge", "Know", "Collects what was public on the day, and nothing later."],
              ["studio", "Explore", "Tests candidate signals and counts every attempt."],
              ["signals", "Signal", "Turns a passed signal into a downgrade probability per issuer."],
              ["credit", "Invest", "Trades only where the expected saving covers the cost."],
              ["learn", "Learn", "A year later, checks what happened and writes it back."]] as [string, string, string][]).map(([k, h, d], i) => (
              <li key={h} className={`k-${k}`}><span className="fw-n">{i + 1}</span><span><b>{h}</b><span className="fw-d">{d}</span></span></li>
            ))}
          </ol>
        </div>
        <p className="small muted">The market is simulated on purpose: one real cause of downgrades is planted in it, next to ten
          decoys. Because the answer is known, every stage can be checked against it.</p>
      </section>

      <Stage id="world" k="learn" n="The test track" icon="database" title="A market with a known answer"
        job="Before trusting a research process, give it an exam with an answer key."
        how={["Rising net leverage raises the chance of a downgrade. That is the one real cause.",
          "Ten other fields look statistically the same but cause nothing. They are the decoys.",
          "A second version of the market has no cause at all; in a third the cause is switched off at the first turn."]}
        takes="A random seed" gives="Financials, ratings, returns"
        chartTitle="Downgraded within a year, by how fast the field rose"
        takeaway={<>Issuers whose leverage rose fastest were downgraded <b>{pct(real[real.length - 1], 1)}</b> of the time, against <b>{pct(real[0], 1)}</b> for the slowest. The decoy shows no pattern.</>}>
        <CauseBars w={W} />
      </Stage>

      <Stage id="know" k="knowledge" n="Stage 1 · Know" icon="book" title="Only what was public that day"
        job="Answers one question for every later stage: what did we know on this date?"
        how={["Every record carries the moment it became public.",
          "A stage asking about day t gets only records published by day t.",
          "Past decisions and their outcomes are stored the same way, so the loop remembers."]}
        takes="Every record, with its publication time" gives="Facts as of the day"
        chartTitle="What a decision on day t is allowed to read"
        takeaway={<>Across {A.seeds} markets, <b>{num(A.traces.found)}</b> of {num(A.traces.checked)} outcomes arrived on time and <b>{A.traces.early}</b> were visible early.</>}>
        <KnownByT />
      </Stage>

      <Stage id="explore" k="studio" n="Stage 2 · Explore" icon="bot" title="Test many ideas, believe few"
        job="Finds signals worth using, and keeps itself honest about how many it tried."
        how={[`Proposes ${D.explore.length} candidate signals and registers every one before testing.`,
          "A judge tests each on periods it was not fitted on.",
          "The bar rises with the number of tries, so trying more does not make luck look like skill."]}
        takes="Facts as of the day" gives="Signals that passed"
        chartTitle={`${D.explore.length} candidates, ${passed.length} passed`}
        takeaway={<>Passed: {passed.map((c: any) => `${c.planted ? "net leverage" : c.field}, ${c.transform === "change" ? "4-quarter change" : "level"}`).join("; ") || "none"}. {passed.every((c: any) => c.planted) ? "No decoy candidate passed." : "A decoy passed."}</>}>
        <CandidateStrip rows={D.explore} pPass={D.p_pass} />
      </Stage>

      <Stage id="signal" k="signals" n="Stage 3 · Signal" icon="activity" title="A probability for every issuer"
        job="Turns a passed signal into a number a portfolio can act on."
        how={["Each quarter, refits a simple model on every outcome known so far.",
          "Scores each issuer: the probability of a downgrade within a year.",
          "A signal that does no better than a plain average for three years running is retired."]}
        takes="Signals that passed" gives="Downgrade probabilities"
        chartTitle="Did high scores mean more downgrades?"
        takeaway={<>Issuers scored {`above ${pct(top.lo)}`} were downgraded <b>{pct(top.rate, 1)}</b> of the time; those scored {`below ${pct(low.hi)}`}, <b>{pct(low.rate, 1)}</b>.</>}>
        <ScoreBands s={D.signal} />
      </Stage>

      <Stage id="invest" k="credit" n="Stage 4 · Invest" icon="briefcase" title="Trade only when it pays"
        job="Decides which names to hold less of, after trading costs."
        how={[`Underweights a name when its downgrade probability is above ${pct(D.enter)}: the level at which the loss avoided covers the cost of trading out and back.`,
          `Returns a name to benchmark when its probability falls below ${pct(D.exit)}, the assumed average rate. In between it does not trade.`,
          "Fixed limits on position size and turnover apply to every trade, and every decision records its reasons."]}
        takes="Downgrade probabilities" gives="Decisions with reasons and costs"
        chartTitle="What the book does at each probability"
        takeaway={<>Only <b>{pct(D.signal.zones.underweight)}</b> of scores were high enough to open a position. A cap on turnover spreads each trade over several quarters.</>}>
        <TradeZones d={D} />
      </Stage>

      <Stage id="learn" k="learn" n="Stage 5 · Learn" icon="refresh" title="Check the outcome, feed it back"
        job="Closes the loop: compares every score and decision with what happened a year later."
        how={["Settles the book each quarter and charges every trade its cost.",
          "Writes each outcome back to the store, where stage 1 reads it.",
          "That record is what retires a signal once its cause is gone."]}
        takes="Decisions and scores" gives="Outcomes, back to stage 1"
        chartTitle="Return against the benchmark, after costs, cumulative"
        takeaway={<>With the cause in place the book ended <b>{pct(D.live.net[last], 2)}</b> ahead of its benchmark. With the cause switched off it ended at <b>{pct(D.stopped.net[last], 2)}</b>: the loop retired the signal at turn {D.stopped.stop_turn} and closed its positions. An outcome takes a year to arrive, so three bad years of results cannot exist sooner.</>}>
        <ReturnPaths live={D.live} stopped={D.stopped} />
      </Stage>

      <section className="grid two">
        <div className="card"><h3>What this shows</h3><ul>
          <li>The five stages work as one loop: each reads what the one before produced.</li>
          <li>It finds a real cause, rejects the decoys and reads nothing from the future.</li>
          <li>It corrects itself: a signal is retired on its own results.</li>
        </ul></div>
        <div className="card"><h3>What it does not show</h3><ul>
          <li>The market is simulated; no real data is used.</li>
          <li>The charts are one market of {A.seeds}, the first one, shown as an example. The tests cover all {A.seeds}.</li>
          <li>The planted cause is strong on purpose. This demonstrates the machine, not a strategy.</li>
        </ul></div>
      </section>

      <section>
        <p className="small muted">Source: <code>{F.source.replace("summary", "demo")}</code>, market {D.seed} of the run of commit <span className="mono">{D.commit}</span>.
          The page shows the run&apos;s numbers; nothing is recomputed here. <Link href="/notebook/flywheel/">The acceptance tests →</Link></p>
      </section>
    </>
  );
}
