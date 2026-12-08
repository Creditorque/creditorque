/* eslint-disable @typescript-eslint/no-explicit-any */
import { site } from "@/lib/data";
import { num, pct } from "@/lib/format";
import { Icon, type IconName } from "@/components/Icon";
import { CauseBars, KnownByT, ScoreBands, TextSample, CandidateStrip, TradeZones, ReturnPaths, StageFlow, type FlowStep } from "@/components/FlywheelDemo";

// One stage of the flywheel prototype, shown on one simulated market: its job, what it takes and
// hands on, one chart, and the steps (subcomponents) inside it. Shown on the capability page of
// that stage and, all together, on the appendix walk-through (ADR-0051).

const TEAM: Record<string, [string, string]> = {
  "signal-search": ["Signal Search", "The signal is scored by the Forge and traded"],
  "skill-audit": ["Skill Audit", "The PM's rule fires insights that are traded"],
  "event-impact-study": ["Event Impact Study", "The rule fires insights and is traded like a PM's rule"],
  picked: ["Chosen for a PM's question", "An answer for the PM; never traded"],
};

// A part of a stage: its method (job, steps) or its result (the chart); both when not given.
export type StagePart = "method" | "result";

function Stage({ part, id, k, n, name, icon, title, job, how, takes, gives, chartTitle, takeaway, flow, children }: {
  part?: StagePart; id: string; k: string; n: string; name: string; icon: IconName; title: string; job: string; how: string[];
  takes: string; gives: string; chartTitle: string; takeaway: React.ReactNode; flow: FlowStep[]; children: React.ReactNode;
}) {
  const text = part !== "result", fig = part !== "method";
  return (
    <section id={id} className={`panel stage k-${k}${part ? ` stage-${part}` : ""}`}>
      {text && <div className="stage-text">
        <div className="stage-head">
          <span className="ax-ico"><Icon name={icon} size={20} /></span>
          <div><span className="ax-role">{n}</span><h2>{name}</h2></div>
        </div>
        <p className="stage-title">{title}</p>
        {part !== "method" && <><p className="stage-job">{job}</p>
        <ul className="stage-how">{how.map((h) => <li key={h}>{h}</li>)}</ul></>}
        <div className="stage-io">
          <span><b>Takes in</b>{takes}</span>
          <Icon name="arrow" size={16} />
          <span><b>Hands on</b>{gives}</span>
        </div>
      </div>}
      {fig && <figure className="stage-fig">
        <figcaption>{chartTitle}</figcaption>
        {children}
        <p className="stage-take">{takeaway}</p>
      </figure>}
      {text && <StageFlow name={name} steps={flow} />}
    </section>
  );
}

export type StageId = "world" | "knowledge" | "signals" | "studio" | "credit" | "learn";

// The run's numbers every stage reads; null when no walk-through has been generated.
function run() {
  const F = site().flywheel, D = F?.demo;
  if (!D) return null;
  const A = F.acceptance, FG = D.forge, W = D.world, real = W.rate[W.factor], passed = D.explore.filter((c: any) => c.passed);
  const top = D.signal.bands[D.signal.bands.length - 1], low = D.signal.bands[0];
  const sum = (a: number[]) => a.reduce((x, y) => x + y, 0), N = D.explore.length;
  const pts = (x: number) => `${(x * 100).toFixed(0)} percentage points`;
  const acct = (pick: (k: string) => boolean) => sum(Object.entries(D.accounts).filter(([k]) => pick(k)).map(([, a]: any) => a.net));
  const last = D.live.net.length - 1, P = D.params, yrs = (q: number) => (q / 4 === 1 ? "a year" : `${q / 4} years`);
  const ST = D.studio, PM = D.pm;
  const realThemes = P.real_themes.join(" or "), fakeTheme = P.themes.filter((t: string) => !P.real_themes.includes(t)).join(" or ");
  return { A, D, FG, W, real, passed, top, low, N, pts, acct, last, P, yrs, ST, PM, realThemes, fakeTheme };
}

export function FlywheelStage({ id, part }: { id: StageId; part?: StagePart }) {
  const r = run();
  if (!r) return null;
  const { A, D, FG, W, real, passed, top, low, N, pts, acct, last, P, yrs, ST, PM, realThemes, fakeTheme } = r;
  switch (id) {
    case "world": return (
        <Stage part={part} id="world" k="learn" n="The test track" name="Simulated Market" icon="database" title="A market with a known answer"
          job="Before trusting a research process, give it an exam with an answer key."
          how={["Rising net leverage raises the chance of a downgrade. That is the real cause in the financials.",
            "Ten other fields look statistically the same but cause nothing. They are the decoys.",
            `Each quarter end every issuer also has a spread and a short written update, public ${P.report_lag_days} days before its financials. Both follow leverage. How long the update is, is a decoy; so, by count, is how much the spread jumps about, which says nothing about the rise in leverage and very little about what follows.`,
            `Market events are the second cause: ${P.themes.length} macro themes, ${P.theme_size} issuers exposed to each. A year after a shock on ${realThemes}, exposed issuers are downgraded far more often; a shock on ${fakeTheme} does nothing.`,
            "A second version of the market has no cause at all; in a third the leverage cause is switched off at the first turn."]}
          takes="A random seed" gives="Financials, ratings, returns"
          flow={[
            { h: "Draw the financials", d: `Each quarter every issuer's net leverage and ${P.decoys} decoy fields each take their own random step, drawn the same way for all of them.` },
            { h: "Quote a spread, write an update", d: "The spread is the quarter's leverage as the market sees it, plus noise. The update has eight topic sentences and up to three of filler; the more leverage rose over the year, the more of them are worded unfavourably.", tag: "public at the quarter end" },
            { h: "Publish with a delay", d: `A quarter's financials become public ${P.report_lag_days} days after it ends.`, tag: "stamped with the date" },
            { h: "Draw the shocks", d: `Each quarter each theme is shocked with probability ${pct(P.shock_p)}; the shock is public that quarter.` },
            { h: "Set the downgrade chance", d: `From the rise in net leverage over the last ${P.cause_q} published quarters; and ${pct(P.shock_hazard)} for an issuer exposed to ${realThemes} in the ${P.shock_lag_q}th quarter after a shock. The decoys do not enter.`, tag: "the answer key" },
            { h: "Draw downgrades and returns", d: `A downgrade is public the day it happens. Each quarter returns ${pct(P.carry_q, 2)} carry; a downgrade that quarter takes ${pct(P.downgrade_loss)} off.` },
            { h: "Hand over the records", d: "Only what an observer could see goes to the store. The answer key stays outside.", tag: "to the Context Engine" },
          ]}
          chartTitle="Downgraded within a year, by how fast the field rose"
          takeaway={<>Issuers whose leverage rose fastest were downgraded <b>{pct(real[real.length - 1], 1)}</b> of the time, against <b>{pct(real[0], 1)}</b> for the slowest. The decoy shows no pattern.</>}>
          <CauseBars w={W} />
        </Stage>
      );
    case "knowledge": return (
        <Stage part={part} id="know" k="knowledge" n="Stage 1 · Know" name="Context Engine" icon="book" title="Only what was public that day"
          job="Answers one question for every later stage: what did we know on this date?"
          how={["Every record carries the moment it became public.",
            "A stage asking about day t gets only records published by day t.",
            "Past decisions and their outcomes are stored the same way, so the loop remembers.",
            "The PM's notes become rules, links and views; a rule fires an insight on every issuer a market event reaches."]}
          takes="Every record and every PM note, with its date" gives="Facts as of the day, insights"
          flow={[
            { h: "Keep every record", d: "The store only adds, never edits. Each record carries the moment it became public.", tag: "one store for all stages" },
            { h: "Cut at the decision day", d: "A request for day t returns the records published by day t and hides the rest." },
            { h: "Build each issuer's file", d: `Its last ${P.horizon_q + 1} published quarters of every field, plus past decisions on it and how they turned out. In this prototype Systematic Credit reads only the list of names from it.`, tag: "to Systematic Credit" },
            { h: "Build each signal's record", d: `How its past scores turned out, grouped into blocks of ${yrs(P.horizon_q)}.`, tag: "to the Agent Studio" },
            { h: "Digest the PM's notes", d: "Each note becomes a rule (trigger, condition, suggested action), a link from an issuer to a theme, or a view on one name. A rule and a link keep the note as their source." },
            { h: "Fire the rules", d: "An event reaches the issuers linked to its theme. Where a rule applies, an insight names the issuer, the rule, the action and the path of records.", tag: "to the PM; to Systematic Credit once the rule is approved" },
          ]}
          chartTitle="What a decision on day t is allowed to read"
          takeaway={<>Across {A.seeds} markets, <b>{num(A.traces.found)}</b> of {num(A.traces.checked)} outcomes arrived on time and <b>{A.traces.early}</b> were visible early.</>}>
          <KnownByT />
        </Stage>
      );
    case "signals": return (
        <Stage part={part} id="signal" k="signals" n="Stage 2 · Signal" name="Signal Forge" icon="activity" title="A forecast for any signal on its list"
          job="Makes signals. It does not judge them."
          how={[`Holds a list of ${N} signal recipes in three families: financial fields (level, change over ${yrs(P.horizon_q)}), the spread (change over ${yrs(P.horizon_q)}, last quarter's move, how much it jumps about) and the quarterly update (tone, length).`,
            "For any recipe, shows how the signal would have forecast in the past, using only what was known then.",
            "Each quarter, scores every issuer with the signals the Agent Studio has approved: the probability of a downgrade within a year."]}
          takes="Facts as of the day" gives="Forecast histories, downgrade probabilities"
          flow={[
            { h: "List the recipes", d: `${N} recipes: ${FG.families.financials.recipes} on financial fields, ${FG.families.spread.recipes} on the spread, ${FG.families.text.recipes} on the text. It needs no approval to make any of them.` },
            { h: "Read the text", d: "A fixed word list turns each update into a number: unfavourable minus favourable words, as a share of both. The length is the number of words." },
            { h: "Forecast the past", d: `Fit on the past, predict the following ${P.test_dates} quarters, move on and repeat. A row whose outcome was not yet known is left out of the fit.`, tag: "to the Agent Studio" },
            { h: "Refit", d: "For an approved signal: one simple model, fitted on every row whose outcome is known by today." },
            { h: "Score", d: `Each issuer's latest value public by today becomes a probability of a downgrade within ${yrs(P.horizon_q)}.` },
            { h: "Attach the evidence", d: "Each score names its signal, the plain rate it must beat and the records it used.", tag: "to Systematic Credit" },
          ]}
          chartTitle="Did high scores mean more downgrades?"
          takeaway={<>By the leverage signal, issuers scored {`above ${pct(top.lo)}`} were downgraded <b>{pct(top.rate, 1)}</b> of the time; those scored {`below ${pct(low.hi)}`}, <b>{pct(low.rate, 1)}</b>.</>}>
          <ScoreBands s={D.signal} />
          <TextSample f={FG} />
        </Stage>
      );
    case "studio": return (
        <Stage part={part} id="explore" k="studio" n="Stage 3 · Explore" name="Autonomous Agent Studio" icon="bot" title="Test many ideas, believe few"
          job="Decides which signals may be used, and keeps itself honest about how many it tried."
          how={[`Proposes ${N} candidate signals and registers every one before testing.`,
            "A judge tests each on the Forge's forecasts for periods the signal was not fitted on.",
            "The bar rises with the number of tries, so trying more does not make luck look like skill.",
            `After approval it keeps checking: a signal that does no better than a plain average for ${yrs(P.suspend_after * P.horizon_q)} running is withdrawn.`,
            "The PM's rules sit the same exam, as a family of their own: each is judged only on the cases it flagged, against the same issuers when it did not.",
            `The work is done by teams picked from a list of ${ST.catalogue.length} scripted agents. A team must hold the evaluator before the reporter, or it is refused before it starts; each team's tries are counted together.`]}
          takes="Forecast histories, live records" gives="Approved signals"
          flow={[
            { h: "Propose", d: `An idea agent picks candidates from the Forge's list: here all ${N}.` },
            { h: "Register", d: "Each candidate is written to the ledger before its forecasts are made, and the list is closed before anything is judged.", tag: "the count is final" },
            { h: "Get the forecasts", d: "The Signal Forge returns each candidate's forecasts for periods it was not fitted on.", tag: "from the Signal Forge" },
            { h: "Judge", d: "A candidate must beat the plain downgrade rate twice: across years and across issuers." },
            { h: "Correct for the count", d: `The bar is tightened for all ${N} tries together. What still passes is approved.`, tag: "to Systematic Credit, scored by the Forge" },
            { h: "Check the record", d: `Every turn: if an approved signal's scores did no better than the plain rate for ${yrs(P.suspend_after * P.horizon_q)} in a row, its approval is withdrawn for good.`, tag: "from the Context Engine" },
            { h: "Audit the PM's rules", d: `All ${PM.skills.length} registered and judged together, once. A rule is approved if the judge passes it and its firing raises the downgrade rate. Approved rules are checked every turn like signals.`, tag: "to Systematic Credit, as insights" },
            { h: "Study the events", d: `Another team proposes one rule per theme whose exposed issuers are published (${ST.events.length} here, one of them a decoy) and tests them the same way. An approved one is traded like a PM's rule.`, tag: "to Systematic Credit, as insights" },
            { h: "Answer the PM's question", d: "The PM asks a question; a team of agents is chosen for it. The verdict goes back to the PM and is never traded.", tag: "to the PM" },
          ]}
          chartTitle={`${N} candidates, ${passed.length} passed`}
          takeaway={<>Passed: {passed.map((c: any) => c.label).join("; ") || "none"}. {passed.every((c: any) => c.caused) ? "No decoy candidate passed: every one that passed reads the leverage cause, from the financials, the spread or the text." : "A decoy passed."}</>}>
          <CandidateStrip rows={D.explore} pPass={D.p_pass} />
        </Stage>
      );
    case "credit": return (
        <Stage part={part} id="invest" k="credit" n="Stage 4 · Invest" name="Systematic Credit" icon="briefcase" title="Trade only when it pays"
          job="Decides which names to hold less of, after trading costs."
          how={[`Underweights a name when its downgrade probability is more than ${pts(D.enter_edge)} above the average rate: the excess at which the loss avoided covers the cost of trading out and back (derived for a signal's score and applied to a rule's insight as well).`,
            "Returns a name to benchmark when its probability falls below the average rate. In between it does not trade. The average is measured, not assumed: each score carries the rate of the history it was fitted on.",
            `Fixed limits apply to every trade: on a single name, on the names exposed to one macro theme together (${pct(P.theme_cap, 1)} of the book) and on turnover. Every decision records its reasons and the signals or rules that opened it.`]}
          takes="Downgrade probabilities" gives="Decisions with reasons and costs"
          flow={[
            { h: "Take the largest excess", d: "Per issuer, across all approved signals and the insights of approved rules: each probability minus its own average rate. For an insight, the rate measured where its rule fired minus the rate of the same issuers otherwise." },
            { h: "Propose", d: `More than ${pts(D.enter_edge)} above average: sell the whole position. Below average: back to benchmark weight. Between: no change.` },
            { h: "Limit positions", d: "A name can go from benchmark weight down to zero, never below. The freed weight is spread evenly over the rest.", tag: "rail 1" },
            { h: "Limit a theme", d: `The names exposed to one macro theme are one bet: a shock hits them together. If their underweights add up to more than ${pct(P.theme_cap, 1)} of the book, all of that theme's are scaled down by the same factor.`, tag: "rail 2" },
            { h: "Limit turnover", d: `If the trades add up to more than ${pct(P.max_turnover)} of the book, all are scaled down together. The book moves only part of the way to a target that is inside the theme limit, so it stays inside too.`, tag: "rail 3" },
            { h: "Record the decision", d: `With its reasons, the three rail checks and its cost: ${(P.cost * 1e4).toFixed(0)} basis points on each of its two legs.`, tag: "to Outcomes" },
          ]}
          chartTitle="What the book does at each excess over the average rate"
          takeaway={<>Only <b>{pct(D.signal.zones.underweight)}</b> of the leverage signal's scores were high enough to open a position. A cap on turnover spreads each trade over several quarters. The theme limit scaled a target in <b>{D.live.capped_turns}</b> of this market&apos;s {D.turns} turns, and the book&apos;s largest weight on one theme was <b>{pct(D.live.theme_weight, 2)}</b>.</>}>
          <TradeZones d={D} />
        </Stage>
      );
    case "learn": return (
        <Stage part={part} id="learn" k="learn" n="Stage 5 · Learn" name="Outcomes" icon="refresh" title="Check the outcome, feed it back"
          job="Closes the loop: compares every score and decision with what happened a year later."
          how={["Settles the book each quarter and charges every trade its cost.",
            "Keeps one account per signal and rule: a position belongs to whatever opened it, and the accounts add up to the book.",
            "Writes each outcome back to the store, where the Context Engine reads it.",
            "That record is what lets the Agent Studio withdraw a signal once its cause is gone."]}
          takes="Decisions and scores" gives="Results, back to the Context Engine"
          flow={[
            { h: "Settle the book", d: "The quarter's return of the book, minus the benchmark's.", tag: "start of the turn" },
            { h: "Split it by source", d: "Each position's part of that return goes to the signal or rule that opened it. The parts add up to the book's return exactly.", tag: "start of the turn" },
            { h: "Resolve what is due", d: `Each decision, score, insight and PM view made ${yrs(P.horizon_q)} ago gets its outcome: downgraded or not.`, tag: "start of the turn" },
            { h: "Write it back", d: "Outcomes go into the store stamped today, before any stage reads it this turn.", tag: "to the Context Engine" },
            { h: "Queue the new ones", d: "This turn's decisions and scores wait for their outcome; trading costs are charged now.", tag: "end of the turn" },
          ]}
          chartTitle="Return against the benchmark, after costs, cumulative"
          takeaway={<>With the cause in place the book ended <b>{pct(D.live.net[last], 2)}</b> ahead of its benchmark. With the leverage cause switched off it ended at <b>{pct(D.stopped.net[last], 2)}</b>: the Studio began withdrawing the signals that read it at turn {D.stopped.stop_turn} and the book closed their positions, while the PM&apos;s rule and the Studio&apos;s own rule went on working. An outcome takes a year to arrive, so three bad years of results cannot exist sooner. By source, with the cause in place: positions opened by the signals earned <b>{pct(acct((k) => k.includes(":")), 2)}</b> after costs, positions opened by the PM&apos;s rules <b>{pct(acct((k) => k.startsWith("skill-")), 2)}</b>, positions opened by the Studio&apos;s own rule <b>{pct(acct((k) => k.startsWith("event-")), 2)}</b>.</>}>
          <ReturnPaths live={D.live} stopped={D.stopped} />
        </Stage>
      );
  }
}

// The experiment every stage's result comes from: one simulated market with a known answer.
export function PrototypeSetup() {
  const r = run();
  if (!r) return null;
  const { A, D, P } = r;
  return (
    <p className="small muted">One simulated market: {D.issuers} issuers, {D.turns} quarterly turns, {P.decoys} decoy fields beside
      the one real cause, so the right answer is known. The checks are repeated on {A.seeds} markets drawn with other seeds.</p>
  );
}

// The Studio's teams in the same market: who is in each, what it tried and what it approved.
export function StudioTeams() {
  const r = run();
  if (!r) return null;
  const { ST } = r;
  return (
        <section id="teams">
          <h2>The Studio&apos;s teams in this market</h2>
          <p className="small muted" style={{ maxWidth: "80ch" }}>A team is a list of agents from the catalogue, in the order they act. Every agent
            here is a script. Three teams are predefined; the fourth was chosen for one question the scripted PM asked: &ldquo;{ST.answers[0].question}&rdquo;</p>
          <div className="tw"><table><tbody>
            <tr><th>Team</th><th>Agents, in order</th><th>Tries registered</th><th>Approved</th><th>What an approval does</th></tr>
            {ST.teams.map((t: any) => (
              <tr key={t.name}>
                <td><b>{TEAM[t.name]?.[0] ?? t.name}</b></td>
                <td className="small">{t.agents.map((a: string) => a.replace("-", " ")).join(" → ")}</td>
                <td>{t.trials}</td><td>{t.approved}</td><td className="small">{TEAM[t.name]?.[1]}</td>
              </tr>
            ))}
          </tbody></table></div>
          <div className="tw"><table><tbody>
            <tr><th>The Studio&apos;s own rules and the PM&apos;s question</th><th>Downgraded after it fired</th><th>Same issuers otherwise</th><th>Verdict</th></tr>
            {[...ST.events, ...ST.answers].map((e: any) => (
              <tr key={e.id}>
                <td><b>{e.question ? "The PM's question" : e.true ? "Rule on the real theme" : "Rule on the decoy theme"}</b> <span className="mono small muted">{e.id}</span></td>
                <td>{pct(e.rate_fired, 1)}</td><td>{pct(e.rate_not_fired, 1)}</td>
                <td>{e.question ? (e.approved ? "yes; reported, not traded" : "not shown; reported, not traded") : e.approved ? "approved; traded" : "turned down"}</td>
              </tr>
            ))}
          </tbody></table></div>
          <details><summary className="small">The catalogue: {ST.catalogue.length} agents</summary>
            <div className="tw"><table><tbody>
              <tr><th>Agent</th><th>Does</th><th>Reads</th><th>Hands on</th></tr>
              {ST.catalogue.map((a: any) => (
                <tr key={a.name}><td><b>{a.name.replace("-", " ")}</b></td><td className="small">{a.does}</td><td className="small">{a.reads}</td><td className="small">{a.returns}</td></tr>
              ))}
            </tbody></table></div>
          </details>
        </section>
  );
}
