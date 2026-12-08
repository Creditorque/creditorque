/* eslint-disable @typescript-eslint/no-explicit-any */
import Link from "next/link";
import { site } from "@/lib/data";
import { num, pct } from "@/lib/format";
import { Icon, type IconName } from "@/components/Icon";
import { PrototypeLoop, CauseBars, KnownByT, CandidateStrip, ScoreBands, TextSample, TradeZones, ReturnPaths, StageFlow, type FlowStep } from "@/components/FlywheelDemo";

export const metadata = { title: "How the flywheel works, in detail" };

const TEAM: Record<string, [string, string]> = {
  "signal-search": ["Signal Search", "The signal is scored by the Forge and traded"],
  "skill-audit": ["Skill Audit", "The PM's rule fires insights that are traded"],
  "event-impact-study": ["Event Impact Study", "The rule fires insights and is traded like a PM's rule"],
  picked: ["Picked by the PM", "An answer for the PM; never traded"],
};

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
  const A = F.acceptance, FG = D.forge, W = D.world, real = W.rate[W.factor], passed = D.explore.filter((c: any) => c.passed);
  const top = D.signal.bands[D.signal.bands.length - 1], low = D.signal.bands[0];
  const won = passed.find((c: any) => c.planted), lost = D.explore.find((c: any) => !c.planted && !c.passed);
  const sum = (a: number[]) => a.reduce((x, y) => x + y, 0), N = D.explore.length;
  const pts = (x: number) => `${(x * 100).toFixed(0)} percentage points`;
  const acct = (pick: (k: string) => boolean) => sum(Object.entries(D.accounts).filter(([k]) => pick(k)).map(([, a]: any) => a.net));
  const vs = (x: number) => `${pct(Math.abs(x), 2)} ${x >= 0 ? "ahead of" : "behind"} its benchmark`;
  const inStore = { form: "A field in the store", d: "Each issuer's published values, cut at the decision day." };
  const recipe = { form: "A recipe with a forecast history", d: `1 of ${N} on the Forge's list. The Forge shows how it would have forecast, period by period, and does not judge it.` };
  const last = D.live.net.length - 1, P = D.params, yrs = (q: number) => (q / 4 === 1 ? "a year" : `${q / 4} years`);
  const ST = D.studio;
  const PM = D.pm, rule = PM.skills.find((k: any) => k.true && k.approved && k.id === "skill-shock"), fake = PM.skills.find((k: any) => !k.true);
  const realThemes = P.real_themes.join(" or "), fakeTheme = P.themes.filter((t: string) => !P.real_themes.includes(t)).join(" or ");
  const share = (k: any) => (k.insights ? pct(k.hits / k.insights) : "none yet");
  const noRecipe = { form: "Not needed", d: "A rule is not a recipe: the Forge makes nothing for it." };
  return (
    <>
      <section className="brief-head">
        <span className="label">Appendix · the loop, step by step</span>
        <h1>Five stages, one loop, shown on one simulated market</h1>
        <p className="lede">The flywheel turns once per quarter. Each stage does one job and hands one thing to the next;
          the last stage feeds the first. A scripted PM tells the loop three rules of thumb, and the loop tests them
          like any signal. Below is the whole loop, then each stage: one chart from a single simulated market, and
          the steps it runs inside. <Link href="/flywheel/">The short version: prototype results →</Link></p>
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
            {([["knowledge", "Know", "Knowledge Engine", "Collects what was public on the day, and nothing later. Files the PM's notes and fires an insight wherever one of the PM's rules applies."],
              ["signals", "Signal", "Signal Forge", "Makes a forecast history and a downgrade probability for any signal on its list. It gives no verdict."],
              ["studio", "Explore", "Autonomous Agent Studio", "Tests candidate signals and the PM's rules, counts every attempt, and withdraws what stops working."],
              ["credit", "Invest", "Systematic Credit", "Trades only where the expected saving covers the cost."],
              ["learn", "Learn", "Outcomes", "A year later, checks what happened and writes it back."]] as [string, string, string, string][]).map(([k, h, name, d], i) => (
              <li key={h} className={`k-${k}`}><span className="fw-n">{i + 1}</span><span><span><b>{name}</b><span className="fw-verb">{h}</span></span><span className="fw-d">{d}</span></span></li>
            ))}
          </ol>
        </div>
        <p className="small muted">The market is simulated on purpose. Two real causes of downgrades are planted in it: one in the
          financials, next to ten decoy fields; one in market events, next to a decoy theme. Because the answer is known, every
          stage can be checked against it.</p>
      </section>

      {won && (
        <section id="path" className="panel">
          <div className="panel-head">
            <div><span className="label">One strategy, start to finish</span><h2>What a strategy becomes at each stage</h2></div>
          </div>
          <p className="stage-job">A strategy starts as an idea: about one field, or as a rule the PM states. Each stage turns it
            into something more concrete, or stops it. Cases from the simulated market:</p>
          <Lane kind="Real cause" name={spec(won)} note="goes all the way round" steps={[
            inStore, recipe,
            { form: "A candidate, then an approved signal", d: `Registered as 1 of ${N}. Still passed after the bar was raised for ${N} tries. From then on the Forge scores ${D.issuers} issuers with it every quarter.` },
            { form: "Positions in the book", d: `Of the scores that could be checked, ${pct(D.signal.zones.underweight)} were more than ${pts(D.enter_edge)} above the average rate. The book made ${num(sum(D.live.decisions))} decisions over ${D.turns} turns on all its signals and rules, each with its reasons and its cost.` },
            { form: "A track record", d: `The book ended ${vs(D.live.net[last])}, after costs. Each outcome is written back once its year is up.`, tag: "back to stage 1" },
          ]} />
          {lost && <Lane kind="Decoy" name={spec(lost)} note="stopped by the judge" steps={[
            inStore, recipe,
            { form: "A candidate, rejected", d: `Registered as 1 of ${N}. Did not clear the judge's bar, so it never reached the book.`, tag: "stopped here" },
            null, null,
          ]} />}
          {D.stopped?.factor_stop_turn && <Lane kind="Cause switched off" name={spec(won)} note="withdrawn on its own results" steps={[
            inStore,
            { form: "A recipe, then live scores", d: "Scored every quarter for as long as the Studio approved it." },
            { form: "Approved, then withdrawn", d: "Passed on its history: the cause was real until the first turn. Withdrawn when its own track record said so.", tag: `withdrawn at turn ${D.stopped.factor_stop_turn}` },
            { form: "Positions, then none from it", d: "Once it is withdrawn the book closes the positions it opened. The book goes on trading the PM's rule and the Studio's own rule, whose cause did not stop." },
            { form: "A failing track record", d: `No better than the plain rate for ${yrs(P.suspend_after * P.horizon_q)} running. The book ended ${vs(D.stopped.net[last])}.`, tag: "back to stage 1, read by stage 3" },
          ]} />}
          {rule && <Lane kind="PM's rule, true" name={rule.text} note="goes all the way round" steps={[
            { form: "A note, filed as a skill", d: `It fires an insight for each issuer linked to ${realThemes} for ${yrs(P.horizon_q)} after a shock, with the records that made it fire.` },
            noRecipe,
            { form: "A rule on trial, then approved", d: `Registered as 1 of ${PM.skills.length} rules. On the history, ${pct(rule.rate_fired)} of the issuers it flagged were downgraded within ${yrs(P.horizon_q)}, against ${pct(rule.rate_not_fired, 1)} of the same issuers otherwise.` },
            { form: "Positions in the book", d: `Each insight counts as the rate measured so far where the rule fired (${pct(rule.rate_fired)} when it was approved), against ${pct(rule.rate_not_fired, 1)} for the same issuers otherwise: more than the ${pts(D.enter_edge)} needed to trade.` },
            { form: "A hit rate", d: `Of ${num(rule.insights)} insights graded during the run, ${share(rule)} were followed by a downgrade.`, tag: "back to stage 1" },
          ]} />}
          {fake && <Lane kind="PM's rule, false" name={fake.text} note={fake.approved ? "approved by mistake" : "stopped by the judge"} steps={[
            { form: "A note, filed as a skill", d: `It fires the same way, for issuers linked to ${fakeTheme}. The PM sees its insights at once.` },
            noRecipe,
            { form: fake.approved ? "A rule on trial, approved" : "A rule on trial, rejected", d: `${pct(fake.rate_fired, 1)} of the issuers it flagged were downgraded, against ${pct(fake.rate_not_fired, 1)} otherwise${fake.approved ? "." : ": no difference the judge accepts."}`, tag: fake.approved ? undefined : "never traded" },
            null,
            { form: "A hit rate all the same", d: `Its ${num(fake.insights)} insights were graded too: ${share(fake)} were followed by a downgrade.`, tag: "back to stage 1" },
          ]} />}
        </section>
      )}

      <section id="pm" className="panel k-knowledge">
        <div className="panel-head">
          <div><span className="label">The person in the loop</span><h2>What the PM said, and what became of it</h2></div>
        </div>
        <p className="stage-job">The PM here is a script. It provides {PM.notes.skill} rules of thumb, {PM.notes.link} links
          (which issuers depend on {P.pm_theme}, something the market does not publish) and {PM.notes.view} views on single
          names. A rule is a hypothesis until it is tested: its insights are shown at once and traded only after the judge approves it.</p>
        <div className="tw"><table><tbody>
          <tr><th>The PM&apos;s rule</th><th>Verdict</th><th>Downgraded after it fired</th><th>Same issuers, otherwise</th><th>Insights graded in the run</th></tr>
          {PM.skills.map((k: any) => (
            <tr key={k.id}>
              <td>{k.text}</td>
              <td><span className={`chip c-${k.approved ? "PASS" : "REJECT"}`}>{k.approved ? "approved" : "rejected"}</span>
                {k.withdrawn_turn && <span className="small muted"> withdrawn at turn {k.withdrawn_turn}, on its own results</span>}</td>
              <td>{pct(k.rate_fired, 1)}</td><td>{pct(k.rate_not_fired, 1)}</td>
              <td>{num(k.insights)}, {share(k)} followed by a downgrade</td>
            </tr>
          ))}
        </tbody></table></div>
        <div className="grid two">
          <div className="card"><h3>One insight, with its evidence</h3>
            <p>On {PM.insight.day} the rule fired for issuer {PM.insight.issuer}: suggested action, {PM.insight.action}. The path that made it fire:</p>
            <ul>{PM.insight.path.map((s: any) => <li key={s.record}><span className="mono small">{s.record}</span>: {s.what}, public {s.public}</li>)}</ul>
            <p className="small muted">Every record on the path was public by the day of the insight. Across {A.seeds} markets, {A.insights.late_records} of the
              records behind {num(A.insights.fired)} insights were not.</p></div>
          <div className="card"><h3>Views on single names</h3>
            <ul>{PM.views.map((v: any) => <li key={v.issuer}>{v.issuer}, {v.day}: underweight, because {v.reason.replace("_", " ")}. {v.hit === 1 ? "Downgraded within a year." : v.hit === 0 ? "Not downgraded within a year." : "Not yet graded."}</li>)}</ul>
            <p className="small muted">A view is recorded and graded, never traded. {PM.views.filter((v: any) => v.decoy).map((v: any) => v.issuer).join(", ")} rests on a decoy field.</p></div>
        </div>
      </section>

      <Stage id="world" k="learn" n="The test track" name="Simulated Market" icon="database" title="A market with a known answer"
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

      <Stage id="signal" k="signals" n="Stage 2 · Signal" name="Signal Forge" icon="activity" title="A forecast for any signal on its list"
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

      <Stage id="explore" k="studio" n="Stage 3 · Explore" name="Autonomous Agent Studio" icon="bot" title="Test many ideas, believe few"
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
          { h: "Check the record", d: `Every turn: if an approved signal's scores did no better than the plain rate for ${yrs(P.suspend_after * P.horizon_q)} in a row, its approval is withdrawn for good.`, tag: "from the Knowledge Engine" },
          { h: "Audit the PM's rules", d: `All ${PM.skills.length} registered and judged together, once. A rule is approved if the judge passes it and its firing raises the downgrade rate. Approved rules are checked every turn like signals.`, tag: "to Systematic Credit, as insights" },
          { h: "Study the events", d: `Another team proposes one rule per theme whose exposed issuers are published (${ST.events.length} here, one of them a decoy) and tests them the same way. An approved one is traded like a PM's rule.`, tag: "to Systematic Credit, as insights" },
          { h: "Answer the PM's question", d: "The PM asks a question and picks the agents for it. The verdict goes back to the PM and is never traded.", tag: "to the PM" },
        ]}
        chartTitle={`${N} candidates, ${passed.length} passed`}
        takeaway={<>Passed: {passed.map((c: any) => c.label).join("; ") || "none"}. {passed.every((c: any) => c.caused) ? "No decoy candidate passed: every one that passed reads the leverage cause, from the financials, the spread or the text." : "A decoy passed."}</>}>
        <CandidateStrip rows={D.explore} pPass={D.p_pass} />
      </Stage>

      <section id="teams">
        <h2>The Studio&apos;s teams in this market</h2>
        <p className="small muted" style={{ maxWidth: "80ch" }}>A team is a list of agents from the catalogue, in the order they act. Every agent
          here is a script. Three teams are predefined; the fourth was picked by the scripted PM for one question: &ldquo;{ST.answers[0].question}&rdquo;</p>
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

      <Stage id="invest" k="credit" n="Stage 4 · Invest" name="Systematic Credit" icon="briefcase" title="Trade only when it pays"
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

      <Stage id="learn" k="learn" n="Stage 5 · Learn" name="Outcomes" icon="refresh" title="Check the outcome, feed it back"
        job="Closes the loop: compares every score and decision with what happened a year later."
        how={["Settles the book each quarter and charges every trade its cost.",
          "Keeps one account per signal and rule: a position belongs to whatever opened it, and the accounts add up to the book.",
          "Writes each outcome back to the store, where the Knowledge Engine reads it.",
          "That record is what lets the Agent Studio withdraw a signal once its cause is gone."]}
        takes="Decisions and scores" gives="Results, back to the Knowledge Engine"
        flow={[
          { h: "Settle the book", d: "The quarter's return of the book, minus the benchmark's.", tag: "start of the turn" },
          { h: "Split it by source", d: "Each position's part of that return goes to the signal or rule that opened it. The parts add up to the book's return exactly.", tag: "start of the turn" },
          { h: "Resolve what is due", d: `Each decision, score, insight and PM view made ${yrs(P.horizon_q)} ago gets its outcome: downgraded or not.`, tag: "start of the turn" },
          { h: "Write it back", d: "Outcomes go into the store stamped today, before any stage reads it this turn.", tag: "to the Knowledge Engine" },
          { h: "Queue the new ones", d: "This turn's decisions and scores wait for their outcome; trading costs are charged now.", tag: "end of the turn" },
        ]}
        chartTitle="Return against the benchmark, after costs, cumulative"
        takeaway={<>With the cause in place the book ended <b>{pct(D.live.net[last], 2)}</b> ahead of its benchmark. With the leverage cause switched off it ended at <b>{pct(D.stopped.net[last], 2)}</b>: the Studio began withdrawing the signals that read it at turn {D.stopped.stop_turn} and the book closed their positions, while the PM&apos;s rule and the Studio&apos;s own rule went on working. An outcome takes a year to arrive, so three bad years of results cannot exist sooner. By source, with the cause in place: positions opened by the signals earned <b>{pct(acct((k) => k.includes(":")), 2)}</b> after costs, positions opened by the PM&apos;s rules <b>{pct(acct((k) => k.startsWith("skill-")), 2)}</b>, positions opened by the Studio&apos;s own rule <b>{pct(acct((k) => k.startsWith("event-")), 2)}</b>.</>}>
        <ReturnPaths live={D.live} stopped={D.stopped} />
      </Stage>

      <section className="grid two">
        <div className="card"><h3>What this shows</h3><ul>
          <li>The five stages work as one loop: each reads what the one before produced.</li>
          <li>It finds a real cause, rejects the decoys and reads nothing from the future.</li>
          <li>A PM&apos;s rule goes through the same judge as a signal: in this market the two true rules are approved and the false one is not, and all three are graded afterwards. Over {A.seeds} markets the main true rule is approved in {A.seeds_with_true_skill_approved}, the narrowed one in {F.skills["skill-shock-leverage"].approved}, the false one in {A.seeds_with_decoy_skill_approved}.</li>
          <li>It corrects itself: a signal is withdrawn on its own results.</li>
        </ul></div>
        <div className="card"><h3>What it does not show</h3><ul>
          <li>The market is simulated; no real data is used.</li>
          <li>The charts are one market of {A.seeds} (market {D.seed}, the first in which the cause was found, the PM&apos;s rule approved and the Studio&apos;s own rule on the real theme approved, and in whose version with the cause switched off the leverage signal was approved too), shown as an example. The tests cover all {A.seeds}.</li>
          <li>The planted causes are strong on purpose, and the event cause lands exactly a year after its shock. This demonstrates the machine, not a strategy.</li>
          <li>The PM is a script, and the links between issuers and themes are given, not extracted from documents.</li>
          <li>The check that withdraws a signal can withdraw something that still works. The leverage signal lost its approval in {A.seeds_with_factor_suspended} of {A.seeds} markets though its cause held (the bar is 2). For the rules no bar was set: it withdrew the main true rule in {F.skills["skill-shock"].withdrawn} of the {F.skills["skill-shock"].approved} markets that approved it, and the narrowed one in {F.skills["skill-shock-leverage"].withdrawn} of {F.skills["skill-shock-leverage"].approved}, though their cause held. The Studio&apos;s own rule was withdrawn in none.</li>
          <li>The spread, the update and the financials all read the same leverage cause, so more approved signals did not mean more return: in an earlier run (system v1.8.0), where one was already approved, three more added nothing before costs. A likely reason, not tested, is that they open the same names. No signal reads the event cause.</li>
          <li>The updates are templates and the reader is a word list. Masking names and dates cannot change what a word list reads; the check is there for a reader that could recognise a company.</li>
          <li>Every agent in the Studio&apos;s catalogue is a script, and the team the PM picked has the same members as the skill audit. The Studio&apos;s own rule fires on the same issuers as the PM&apos;s rule after a shock on energy, so the two share those positions.</li>
          <li>The event cause was made stronger one version ago (system v1.9.0), after the Studio&apos;s rule failed its bar on practice markets (11 of 20). The numbers here are not comparable with runs before that one.</li>
          <li>The limit on a theme costs return here and is not shown to prevent a loss. Before it, a rule that fired on a whole theme held twice as much, and the {A.seeds} markets earned about twice as much before costs. In this simulated market a wrong underweight loses only its trading costs, so there is no loss for the limit to prevent, and its size ({pct(P.theme_cap, 1)}, half a turn&apos;s turnover) is a convention, not a measured risk.</li>
          <li>The guarantee that the book stays inside the limit holds only while the links do not change after the first turn (here they do not). The limit caps weight and not risk (every issuer loses the same on a downgrade here), and leaves issuers linked to no theme without a group limit.</li>
        </ul></div>
      </section>

      <section>
        <p className="small muted">Source: <code>{F.source.replace("summary", "demo")}</code>, market {D.seed} of the run of commit <span className="mono">{D.commit}</span>.
          The page shows the run&apos;s numbers; nothing is recomputed here. <Link href="/notebook/flywheel/">The acceptance tests →</Link></p>
      </section>
    </>
  );
}
