/* eslint-disable @typescript-eslint/no-explicit-any */
import Link from "next/link";
import { site } from "@/lib/data";
import { num, pct } from "@/lib/format";
import { Icon } from "@/components/Icon";
import { PrototypeLoop } from "@/components/FlywheelDemo";
import { FlywheelStage, StudioTeams } from "@/components/FlywheelStages";

export const metadata = { title: "How the flywheel works, in detail" };

const STAGES: [string, string][] = [["knowledge", "Context Engine"], ["signals", "Signal Forge"],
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
  const A = F.acceptance, passed = D.explore.filter((c: any) => c.passed);
  const won = passed.find((c: any) => c.planted), lost = D.explore.find((c: any) => !c.planted && !c.passed);
  const sum = (a: number[]) => a.reduce((x, y) => x + y, 0), N = D.explore.length;
  const pts = (x: number) => `${(x * 100).toFixed(0)} percentage points`;
  const vs = (x: number) => `${pct(Math.abs(x), 2)} ${x >= 0 ? "ahead of" : "behind"} its benchmark`;
  const inStore = { form: "A field in the store", d: "Each issuer's published values, cut at the decision day." };
  const recipe = { form: "A recipe with a forecast history", d: `1 of ${N} on the Forge's list. The Forge shows how it would have forecast, period by period, and does not judge it.` };
  const last = D.live.net.length - 1, P = D.params, yrs = (q: number) => (q / 4 === 1 ? "a year" : `${q / 4} years`);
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
            {([["knowledge", "Know", "Context Engine", "Collects what was public on the day, and nothing later. Files the PM's notes and fires an insight wherever one of the PM's rules applies."],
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

      <FlywheelStage id="world" />
      <FlywheelStage id="knowledge" />
      <FlywheelStage id="signals" />
      <FlywheelStage id="studio" />
      <StudioTeams />
      <FlywheelStage id="credit" />
      <FlywheelStage id="learn" />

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
          <li>Every agent in the Studio&apos;s catalogue is a script, and the team chosen for the PM&apos;s question has the same members as the skill audit. The Studio&apos;s own rule fires on the same issuers as the PM&apos;s rule after a shock on energy, so the two share those positions.</li>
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
