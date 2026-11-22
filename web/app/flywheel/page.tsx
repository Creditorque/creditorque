/* eslint-disable @typescript-eslint/no-explicit-any */
import Link from "next/link";
import { site } from "@/lib/data";
import { num, pct } from "@/lib/format";
import { Icon, type IconName } from "@/components/Icon";
import { PrototypeLoop, CauseBars, KnownByT, CandidateStrip, ScoreBands, TradeZones, ReturnPaths, StageFlow, type FlowStep } from "@/components/FlywheelDemo";

export const metadata = { title: "How the flywheel works" };

function Stage({ id, k, n, name, icon, title, job, how, takes, gives, chartTitle, takeaway, flow, children }: {
  id: string; k: string; n: string; name: string; icon: IconName; title: string; job: string; how: string[];
  takes: string; gives: string; chartTitle: string; takeaway: React.ReactNode; flow: FlowStep[]; children: React.ReactNode;
}) {
  return (
    <section id={id} className={`panel stage k-${k}`}>
      <div className="stage-text">
        <div className="stage-head">
          <span className="ax-ico"><Icon name={icon} size={20} /></span>
          <div><span className="ax-role">{n}</span><h2>{name}</h2></div>
        </div>
        <p className="stage-title">{title}</p>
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
      <StageFlow name={name} steps={flow} />
    </section>
  );
}

const STAGES: [string, string][] = [["knowledge", "Knowledge Engine"], ["signals", "Signal Forge"],
  ["studio", "Autonomous Agent Studio"], ["credit", "Systematic Credit"], ["learn", "Outcomes"]];
const spec = (c: any) => `${c.planted ? "net leverage" : c.field}, ${c.transform === "change" ? "4-quarter change" : "level"}`;

// One strategy's way through the five stages: what it is at each stage, and where it stops.
type Step = { form: string; d: string; tag?: string } | null;
function Lane({ kind, name, note, steps }: { kind: string; name: string; note: string; steps: Step[] }) {
  return (
    <div className="spath">
      <div className="spath-head"><span className="tg">{kind}</span><b>{name}</b><span className="muted">{note}</span></div>
      <ol className="sflow" aria-label={`${name}: its way through the five stages`}>
        {STAGES.map(([k, stage], i) => {
          const st = steps[i];
          return (
            <li key={k} className={`k-${k}${st ? "" : " off"}`}>
              <span className="ax-role">{i + 1} · {stage}</span>
              {st ? <><b>{st.form}</b><span className="sflow-d">{st.d}</span>{st.tag && <span className="sflow-tag">{st.tag}</span>}</>
                : <span className="sflow-d">Not reached</span>}
            </li>
          );
        })}
      </ol>
    </div>
  );
}

export default function HowItWorks() {
  const F = site().flywheel, D = F?.demo;
  if (!D) return <p>No walk-through yet: run <code>scripts/flywheel_demo.py</code> on an acceptance run.</p>;
  const A = F.acceptance, W = D.world, real = W.rate[W.factor], passed = D.explore.filter((c: any) => c.passed);
  const top = D.signal.bands[D.signal.bands.length - 1], low = D.signal.bands[0];
  const won = passed.find((c: any) => c.planted), lost = D.explore.find((c: any) => !c.planted && !c.passed);
  const sum = (a: number[]) => a.reduce((x, y) => x + y, 0), N = D.explore.length;
  const vs = (x: number) => `${pct(Math.abs(x), 2)} ${x >= 0 ? "ahead of" : "behind"} its benchmark`;
  const inStore = { form: "A field in the store", d: "Each issuer's published values, cut at the decision day." };
  const recipe = { form: "A recipe with a forecast history", d: `1 of ${N} on the Forge's list. The Forge shows how it would have forecast, period by period, and does not judge it.` };
  const last = D.live.net.length - 1, P = D.params, yrs = (q: number) => (q / 4 === 1 ? "a year" : `${q / 4} years`);
  return (
    <>
      <section className="brief-head">
        <span className="label">Prototype · how it works</span>
        <h1>Five stages, one loop, shown on one simulated market</h1>
        <p className="lede">The flywheel turns once per quarter. Each stage does one job and hands one thing to the next;
          the last stage feeds the first. Below is the whole loop, then each stage: one chart from a single
          simulated market, and the steps it runs inside.</p>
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
            {([["knowledge", "Know", "Knowledge Engine", "Collects what was public on the day, and nothing later."],
              ["signals", "Signal", "Signal Forge", "Makes a forecast history and a downgrade probability for any signal on its list. It gives no verdict."],
              ["studio", "Explore", "Autonomous Agent Studio", "Tests candidate signals, counts every attempt, and withdraws a signal that stops working."],
              ["credit", "Invest", "Systematic Credit", "Trades only where the expected saving covers the cost."],
              ["learn", "Learn", "Outcomes", "A year later, checks what happened and writes it back."]] as [string, string, string, string][]).map(([k, h, name, d], i) => (
              <li key={h} className={`k-${k}`}><span className="fw-n">{i + 1}</span><span><span><b>{name}</b><span className="fw-verb">{h}</span></span><span className="fw-d">{d}</span></span></li>
            ))}
          </ol>
        </div>
        <p className="small muted">The market is simulated on purpose: one real cause of downgrades is planted in it, next to ten
          decoys. Because the answer is known, every stage can be checked against it.</p>
      </section>

      {won && (
        <section id="path" className="panel">
          <div className="panel-head">
            <div><span className="label">One strategy, start to finish</span><h2>What a strategy becomes at each stage</h2></div>
          </div>
          <p className="stage-job">A strategy starts as an idea about one field. Each stage turns it into something more concrete,
            or stops it. Three cases from the simulated market:</p>
          <Lane kind="Real cause" name={spec(won)} note="goes all the way round" steps={[
            inStore, recipe,
            { form: "A candidate, then an approved signal", d: `Registered as 1 of ${N}. Still passed after the bar was raised for ${N} tries. From then on the Forge scores ${D.issuers} issuers with it every quarter.` },
            { form: "Positions in the book", d: `Of the scores that could be checked, ${pct(D.signal.zones.underweight)} were above ${pct(D.enter)}. ${num(sum(D.live.decisions))} decisions over ${D.turns} turns, each with its reasons and its cost.` },
            { form: "A track record", d: `The book ended ${vs(D.live.net[last])}, after costs. Each outcome is written back once its year is up.`, tag: "back to stage 1" },
          ]} />
          {lost && <Lane kind="Decoy" name={spec(lost)} note="stopped by the judge" steps={[
            inStore, recipe,
            { form: "A candidate, rejected", d: `Registered as 1 of ${N}. Did not clear the judge's bar, so it never reached the book.`, tag: "stopped here" },
            null, null,
          ]} />}
          {D.stopped?.stop_turn && <Lane kind="Cause switched off" name={spec(won)} note="withdrawn on its own results" steps={[
            inStore,
            { form: "A recipe, then live scores", d: "Scored every quarter for as long as the Studio approved it." },
            { form: "Approved, then withdrawn", d: "Passed on its history: the cause was real until the first turn. Withdrawn when its own track record said so.", tag: `withdrawn at turn ${D.stopped.stop_turn}` },
            { form: "Positions, then none", d: `${num(sum(D.stopped.decisions))} decisions, the last of them closing the positions.` },
            { form: "A failing track record", d: `No better than the plain rate for ${yrs(P.suspend_after * P.horizon_q)} running. The book ended ${vs(D.stopped.net[last])}.`, tag: "back to stage 1, read by stage 3" },
          ]} />}
        </section>
      )}

      <Stage id="world" k="learn" n="The test track" name="Simulated Market" icon="database" title="A market with a known answer"
        job="Before trusting a research process, give it an exam with an answer key."
        how={["Rising net leverage raises the chance of a downgrade. That is the one real cause.",
          "Ten other fields look statistically the same but cause nothing. They are the decoys.",
          "A second version of the market has no cause at all; in a third the cause is switched off at the first turn."]}
        takes="A random seed" gives="Financials, ratings, returns"
        flow={[
          { h: "Draw the financials", d: `Each quarter every issuer's net leverage and ${P.decoys} decoy fields each take their own random step, drawn the same way for all of them.` },
          { h: "Publish with a delay", d: `A quarter's financials become public ${P.report_lag_days} days after it ends.`, tag: "stamped with the date" },
          { h: "Set the downgrade chance", d: `From the rise in net leverage over the last ${P.cause_q} published quarters. The decoys do not enter.`, tag: "the answer key" },
          { h: "Draw downgrades and returns", d: `A downgrade is public the day it happens. Each quarter returns ${pct(P.carry_q, 2)} carry; a downgrade that quarter takes ${pct(P.downgrade_loss)} off.` },
          { h: "Hand over the records", d: "Only what an observer could see goes to the store. The answer key stays outside.", tag: "to the Knowledge Engine" },
        ]}
        chartTitle="Downgraded within a year, by how fast the field rose"
        takeaway={<>Issuers whose leverage rose fastest were downgraded <b>{pct(real[real.length - 1], 1)}</b> of the time, against <b>{pct(real[0], 1)}</b> for the slowest. The decoy shows no pattern.</>}>
        <CauseBars w={W} />
      </Stage>

      <Stage id="know" k="knowledge" n="Stage 1 · Know" name="Knowledge Engine" icon="book" title="Only what was public that day"
        job="Answers one question for every later stage: what did we know on this date?"
        how={["Every record carries the moment it became public.",
          "A stage asking about day t gets only records published by day t.",
          "Past decisions and their outcomes are stored the same way, so the loop remembers."]}
        takes="Every record, with its publication time" gives="Facts as of the day"
        flow={[
          { h: "Keep every record", d: "The store only adds, never edits. Each record carries the moment it became public.", tag: "one store for all stages" },
          { h: "Cut at the decision day", d: "A request for day t returns the records published by day t and hides the rest." },
          { h: "Build each issuer's file", d: `Its last ${P.horizon_q + 1} published quarters of every field, plus past decisions on it and how they turned out. In this prototype Systematic Credit reads only the list of names from it.`, tag: "to Systematic Credit" },
          { h: "Build each signal's record", d: `How its past scores turned out, grouped into blocks of ${yrs(P.horizon_q)}.`, tag: "to the Agent Studio" },
        ]}
        chartTitle="What a decision on day t is allowed to read"
        takeaway={<>Across {A.seeds} markets, <b>{num(A.traces.found)}</b> of {num(A.traces.checked)} outcomes arrived on time and <b>{A.traces.early}</b> were visible early.</>}>
        <KnownByT />
      </Stage>

      <Stage id="signal" k="signals" n="Stage 2 · Signal" name="Signal Forge" icon="activity" title="A forecast for any signal on its list"
        job="Makes signals. It does not judge them."
        how={[`Holds a list of ${N} signal recipes: each field, as its level and as its change over ${yrs(P.horizon_q)}.`,
          "For any recipe, shows how the signal would have forecast in the past, using only what was known then.",
          "Each quarter, scores every issuer with the signals the Agent Studio has approved: the probability of a downgrade within a year."]}
        takes="Facts as of the day" gives="Forecast histories, downgrade probabilities"
        flow={[
          { h: "List the recipes", d: `${N} recipes: each field, as its level and as its ${P.horizon_q}-quarter change. It needs no approval to make any of them.` },
          { h: "Forecast the past", d: `Fit on the past, predict the following ${P.test_dates} quarters, move on and repeat. A row whose outcome was not yet known is left out of the fit.`, tag: "to the Agent Studio" },
          { h: "Refit", d: "For an approved signal: one simple model, fitted on every row whose outcome is known by today." },
          { h: "Score", d: `Each issuer's latest published value becomes a probability of a downgrade within ${yrs(P.horizon_q)}.` },
          { h: "Attach the evidence", d: "Each score names its signal, the plain rate it must beat and the records it used.", tag: "to Systematic Credit" },
        ]}
        chartTitle="Did high scores mean more downgrades?"
        takeaway={<>Issuers scored {`above ${pct(top.lo)}`} were downgraded <b>{pct(top.rate, 1)}</b> of the time; those scored {`below ${pct(low.hi)}`}, <b>{pct(low.rate, 1)}</b>.</>}>
        <ScoreBands s={D.signal} />
      </Stage>

      <Stage id="explore" k="studio" n="Stage 3 · Explore" name="Autonomous Agent Studio" icon="bot" title="Test many ideas, believe few"
        job="Decides which signals may be used, and keeps itself honest about how many it tried."
        how={[`Proposes ${N} candidate signals and registers every one before testing.`,
          "A judge tests each on the Forge's forecasts for periods the signal was not fitted on.",
          "The bar rises with the number of tries, so trying more does not make luck look like skill.",
          `After approval it keeps checking: a signal that does no better than a plain average for ${yrs(P.suspend_after * P.horizon_q)} running is withdrawn.`]}
        takes="Forecast histories, live records" gives="Approved signals"
        flow={[
          { h: "Propose", d: `An idea agent picks candidates from the Forge's list: here all ${N}.` },
          { h: "Register", d: "Each candidate is written to the ledger before its forecasts are made, and the list is closed before anything is judged.", tag: "the count is final" },
          { h: "Get the forecasts", d: "The Signal Forge returns each candidate's forecasts for periods it was not fitted on.", tag: "from the Signal Forge" },
          { h: "Judge", d: "A candidate must beat the plain downgrade rate twice: across years and across issuers." },
          { h: "Correct for the count", d: `The bar is tightened for all ${N} tries together. What still passes is approved.`, tag: "to Systematic Credit, scored by the Forge" },
          { h: "Check the record", d: `Every turn: if an approved signal's scores did no better than the plain rate for ${yrs(P.suspend_after * P.horizon_q)} in a row, its approval is withdrawn for good.`, tag: "from the Knowledge Engine" },
        ]}
        chartTitle={`${N} candidates, ${passed.length} passed`}
        takeaway={<>Passed: {passed.map(spec).join("; ") || "none"}. {passed.every((c: any) => c.planted) ? "No decoy candidate passed." : "A decoy passed."}</>}>
        <CandidateStrip rows={D.explore} pPass={D.p_pass} />
      </Stage>

      <Stage id="invest" k="credit" n="Stage 4 · Invest" name="Systematic Credit" icon="briefcase" title="Trade only when it pays"
        job="Decides which names to hold less of, after trading costs."
        how={[`Underweights a name when its downgrade probability is above ${pct(D.enter)}: the level at which the loss avoided covers the cost of trading out and back.`,
          `Returns a name to benchmark when its probability falls below ${pct(D.exit)}, the assumed average rate. In between it does not trade.`,
          "Fixed limits on position size and turnover apply to every trade, and every decision records its reasons."]}
        takes="Downgrade probabilities" gives="Decisions with reasons and costs"
        flow={[
          { h: "Take the highest score", d: "Per issuer, across all live signals." },
          { h: "Propose", d: `Above ${pct(D.enter)}: sell the whole position. Below ${pct(D.exit)}: back to benchmark weight. Between: no change.` },
          { h: "Limit positions", d: "A name can go from benchmark weight down to zero, never below. The freed weight is spread evenly over the rest.", tag: "rail 1" },
          { h: "Limit turnover", d: `If the trades add up to more than ${pct(P.max_turnover)} of the book, all are scaled down together.`, tag: "rail 2" },
          { h: "Record the decision", d: `With its reasons, both rail checks and its cost: ${(P.cost * 1e4).toFixed(0)} basis points on each of its two legs.`, tag: "to Outcomes" },
        ]}
        chartTitle="What the book does at each probability"
        takeaway={<>Only <b>{pct(D.signal.zones.underweight)}</b> of scores were high enough to open a position. A cap on turnover spreads each trade over several quarters.</>}>
        <TradeZones d={D} />
      </Stage>

      <Stage id="learn" k="learn" n="Stage 5 · Learn" name="Outcomes" icon="refresh" title="Check the outcome, feed it back"
        job="Closes the loop: compares every score and decision with what happened a year later."
        how={["Settles the book each quarter and charges every trade its cost.",
          "Writes each outcome back to the store, where the Knowledge Engine reads it.",
          "That record is what lets the Agent Studio withdraw a signal once its cause is gone."]}
        takes="Decisions and scores" gives="Results, back to the Knowledge Engine"
        flow={[
          { h: "Settle the book", d: "The quarter's return of the book, minus the benchmark's.", tag: "start of the turn" },
          { h: "Resolve what is due", d: `Each decision and score made ${yrs(P.horizon_q)} ago gets its outcome: downgraded or not.`, tag: "start of the turn" },
          { h: "Write it back", d: "Outcomes go into the store stamped today, before any stage reads it this turn.", tag: "to the Knowledge Engine" },
          { h: "Queue the new ones", d: "This turn's decisions and scores wait for their outcome; trading costs are charged now.", tag: "end of the turn" },
        ]}
        chartTitle="Return against the benchmark, after costs, cumulative"
        takeaway={<>With the cause in place the book ended <b>{pct(D.live.net[last], 2)}</b> ahead of its benchmark. With the cause switched off it ended at <b>{pct(D.stopped.net[last], 2)}</b>: the Studio withdrew the signal at turn {D.stopped.stop_turn} and the book closed its positions. An outcome takes a year to arrive, so three bad years of results cannot exist sooner.</>}>
        <ReturnPaths live={D.live} stopped={D.stopped} />
      </Stage>

      <section className="grid two">
        <div className="card"><h3>What this shows</h3><ul>
          <li>The five stages work as one loop: each reads what the one before produced.</li>
          <li>It finds a real cause, rejects the decoys and reads nothing from the future.</li>
          <li>It corrects itself: a signal is withdrawn on its own results.</li>
        </ul></div>
        <div className="card"><h3>What it does not show</h3><ul>
          <li>The market is simulated; no real data is used.</li>
          <li>The charts are one market of {A.seeds}, the first one, shown as an example. The tests cover all {A.seeds}.</li>
          <li>The planted cause is strong on purpose. This demonstrates the machine, not a strategy.</li>
          <li>Designed and not yet running: a PM who provides notes, a knowledge layer of macro themes and market events,
            signals from bond time series and text, a catalogue of agents and teams, a risk model and attribution.</li>
        </ul></div>
      </section>

      <section>
        <p className="small muted">Source: <code>{F.source.replace("summary", "demo")}</code>, market {D.seed} of the run of commit <span className="mono">{D.commit}</span>.
          The page shows the run&apos;s numbers; nothing is recomputed here. <Link href="/notebook/flywheel/">The acceptance tests →</Link></p>
      </section>
    </>
  );
}
