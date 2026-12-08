/* eslint-disable @typescript-eslint/no-explicit-any */
import { site } from "@/lib/data";
import { num, pct } from "@/lib/format";

export const metadata = { title: "Flywheel prototype" };

// One row per acceptance condition: the question a reader would ask, what the run measured,
// the per-seed flag written by scripts/flywheel_report.py, and the result as the run wrote it.
// The bar is the condition's own text from acceptance.json, in the order the run wrote them.
type Row = { q: string; how: string; flag: string; result: (a: any) => string };
const ROWS: Row[] = [
  { q: "Does it find the real cause?", how: "Seeds in which the planted factor passes the judge.",
    flag: "factor_found", result: (a) => `${a.factor_passed} of ${a.seeds} markets` },
  { q: "Is it fooled by the decoys?", how: "Decoys as a share of everything that passed.",
    flag: "no_decoy", result: (a) => `${pct(a.decoy_share_of_passes)} of passes` },
  { q: "Does it invent a cause where there is none?", how: "The same seeds on a world with no cause: seeds in which anything passes.",
    flag: "null_clean", result: (a) => `${a.null_seeds_with_a_pass} of ${a.seeds} markets` },
  { q: "Does anything see the future?", how: "Every decision's outcome must reach Know four quarters later, and never earlier.",
    flag: "traces_on_time", result: (a) => `${num(a.traces.found)} of ${num(a.traces.checked)} on time, ${a.traces.early} early` },
  { q: "Does it pay for its own trading?", how: "Seeds whose active return is above zero after costs.",
    flag: "net_positive", result: (a) => `${a.seeds_with_positive_active_return} of ${a.seeds} markets` },
  { q: "Does it drop a signal that still works?", how: "Seeds in which the real factor is suspended although its cause holds.",
    flag: "kept", result: (a) => `${a.seeds_with_factor_suspended} of ${a.seeds} markets` },
  { q: "Does it drop a signal that stopped working?", how: "The same seeds on a world whose cause stops: seeds in which the factor is suspended.",
    flag: "stopped", result: (a) => `${a.cause_stops_seeds_with_factor_suspended} of ${a.seeds} markets` },
  { q: "Does it approve a PM's rule that is true, and turn down one that is not?", how: "Seeds in which the PM's rule on the two real themes passes the judge (the squares), and seeds in which the rule on the decoy theme does.",
    flag: "true_skill", result: (a) => `true rule ${a.seeds_with_true_skill_approved} of ${a.seeds}, decoy rule ${a.seeds_with_decoy_skill_approved}` },
  { q: "Does an insight use anything not yet public?", how: "Every record on every insight's evidence path, against the day the world published it.",
    flag: "no_look_ahead", result: (a) => `${a.insights.late_records} late, in ${num(a.insights.fired)} insights` },
  { q: "Do the leverage signal's own positions pay for themselves?", how: "Seeds in which the positions opened by the planted factor end above zero after their own costs. Empty: the factor was not found, so it opened nothing.",
    flag: "own_positive", result: (a) => `${a.seeds_with_factor_account_positive} of ${a.seeds} markets` },
  { q: "Is every part of the return accounted for?", how: "One account per signal and rule; their sum against the book's active return at every turn, and their costs against the book's, in all three worlds.",
    flag: "accounts_sum", result: (a) => `largest gap ${a.largest_attribution_gap.toExponential(1)}` },
  { q: "Does it find the cause in prices and in words, not only in financial statements?", how: "Seeds in which the spread-change recipe and the tone recipe both pass the judge. Also, every text is read again with its issuer name and date masked: its tone must not change.",
    flag: "inputs_found", result: (a) => `spread ${a.seeds_with_spread_recipe_approved} of ${a.seeds}, tone ${a.seeds_with_tone_recipe_approved}; largest change of tone in ${num(a.texts_read)} masked texts: ${a.largest_masked_tone_gap === 0 ? "0" : a.largest_masked_tone_gap.toFixed(2)}` },
  { q: "Does every team count what it tries, and does a rule the Studio proposed itself pass?", how: "In all three worlds of a seed, the four teams judged and every line of their reports is a registered trial that ended; and the Studio's rule on the real published theme passes the judge (the squares). The rule on the decoy theme may pass in at most 2 seeds, and nothing in more than 2 seeds with no cause.",
    flag: "studio_ok", result: (a) => `teams complete in ${a.runs_with_four_complete_teams} of ${3 * a.seeds} runs; true rule ${a.seeds_with_true_event_hypothesis_approved} of ${a.seeds}, decoy rule ${a.seeds_with_decoy_event_hypothesis_approved}, no-cause world ${a.null_seeds_with_an_event_hypothesis_or_answer_approved}` },
  { q: "Can one event move too much of the book?", how: "The names exposed to one macro theme are one bet. At every turn of all three worlds of a seed, their underweights together, read from the book Outcomes keeps, must stay inside the cap (the squares); and the limit must have scaled a target in at least one market, since a cap that never binds would show nothing.",
    flag: "cap_ok", result: (a) => `largest ${pct(a.largest_theme_weight, 2)} of the book; the limit scaled a target in ${a.seeds_where_the_theme_cap_bound} of ${a.seeds} markets` },
];

const TEAM: Record<string, string> = {
  "signal-search": "Signal Search", "skill-audit": "Skill Audit", "event-impact-study": "Event Impact Study", picked: "Chosen for a PM's question",
};

const SOURCE: Record<string, string> = {
  "change:net_leverage": "The leverage signal",
  "change:spread": "Spread, change over a year",
  "momentum:spread": "Spread, last quarter's move",
  "tone:text": "Tone of the quarterly update",
  "event-energy": "The Studio's rule on energy shocks",
  "skill-shock": "The PM's true rule",
  "skill-shock-leverage": "The PM's narrowed rule",
  "skill-shock-decoy": "The PM's decoy rule",
};

const STAGES: [string, string, string][] = [
  ["1 · Know", "Builds each issuer's context from what was public on the day, and each signal's live record. Digests the PM's notes into rules, links and views, and fires an insight, with its evidence path, wherever a rule applies.", "Context, live record, insights"],
  ["2 · Signal", "Makes each candidate signal's forecast history when asked, from financial fields, a spread series or a quarterly text, and scores every issuer with the signals the Studio has approved. It gives no verdict.", "Forecast histories, downgrade probabilities"],
  ["3 · Explore", "At the first turn, proposes a family of candidate signals and sends every one to the judge; the family size is fixed before judging. Tests the PM's rules the same way, as a family of their own. Each later turn it withdraws a signal or a rule whose live record turned against it.", "Approved signals and rules"],
  ["4 · Invest", "Underweights a name only when the expected loss avoided covers a round trip of trading costs.", "Decisions, with reasons"],
  ["5 · Learn", "A year later, compares each score, decision, insight and PM view with what happened and writes the outcome back. Splits the book's return among the signals and rules that opened its positions.", "Outcomes, back to stage 1; one account per source"],
];

function Strip({ seeds, flag }: { seeds: any[]; flag: string }) {
  const ok = seeds.filter((s) => s[flag] === true).length;
  return (
    <span className="seedstrip" role="img" aria-label={`${ok} of ${seeds.length} markets as wanted`}>
      {seeds.map((s) => <i key={s.seed} className={s[flag] === null ? "na" : s[flag] ? "ok" : "no"} title={`seed ${s.seed}`}>{s[flag] === false ? "✕" : ""}</i>)}
    </span>
  );
}

export default function FlywheelPrototype() {
  const F = site().flywheel;
  if (!F) return <p>No flywheel summary yet: run <code>scripts/flywheel_report.py</code> on an acceptance run.</p>;
  const A = F.acceptance, bars = Object.entries(A.conditions) as [string, boolean][];
  const met = bars.filter(([, v]) => v).length;
  return (
    <>
      <section>
        <span className="label">Appendix · Acceptance tests</span>
        <h1>The whole loop runs, on a world where the answer is known</h1>
        <p className="lede">Five stages run as one closed loop: gather what is known, forecast with every candidate signal,
          judge which signals to trust, trade, then check the outcome and feed it back. The prototype runs on a simulated credit market with two planted
          causes (one in the financials beside ten decoy fields, one in market events beside a decoy theme), and a scripted PM
          who states three rules of thumb, so every claim can be checked against the truth.
          {" "}<a href="/flywheel/">Prototype results, with charts →</a></p>
        <div className="tiles">
          <div className="tile"><div className="n">{met} of {bars.length}</div><div className="small muted">acceptance conditions met, bars set before the run</div></div>
          <div className="tile"><div className="n">{A.factor_passed} / {A.seeds}</div><div className="small muted">simulated markets in which it found the real cause</div></div>
          <div className="tile"><div className="n">{pct(A.decoy_share_of_passes)}</div><div className="small muted">of what passed was a decoy</div></div>
          <div className="tile"><div className="n">{A.traces.early}</div><div className="small muted">of {num(A.traces.checked)} outcomes seen before they happened</div></div>
        </div>
      </section>

      <section className="card plain">
        <span className="label">In plain words</span>
        <p style={{ margin: 0 }}>A research process is only worth trusting if it can be wrong in public. Here it is put in
          a market we built ourselves, where we know which patterns are real and which are noise. Then we ask {bars.length}
          questions: does it find the real one, ignore the noise, stay quiet when there is nothing, never peek at the
          future, earn more than it spends on trading, keep a signal that works, withdraw one that stopped working,
          tell a PM&apos;s true rule from a false one, show the PM nothing that was not yet public, pay its way
          on the signal&apos;s own positions, account for every part of its return, find the same
          cause in prices and in text, and count every try of every team while a rule the Studio proposed itself passes.
          It passes {met} of {bars.length}. The world is a mock, so this shows that the machine is built correctly, not that a
          strategy makes money.</p>
      </section>

      <section>
        <h2>{bars.length} questions, each with a bar set before the run</h2>
        <p className="small muted" style={{ maxWidth: "80ch" }}>{A.seeds} simulated markets (seeds 0 to {A.seeds - 1}), run once in this
          configuration. The version before was accepted on these same markets in the same world, without the limit on a theme; the limit&apos;s
          size was fixed before any run with it and one value was run. Versions before that used the same seed numbers on different worlds. Each square is one
          market: filled when the outcome is the one wanted, crossed when it is not, empty when there was nothing
          to check (a market in which no signal passed has nothing to keep and no decision to trace).</p>
        <div className="tw"><table><tbody>
          <tr><th>Question</th><th>What was measured</th><th>Bar</th><th>Result</th><th>Per market</th><th>Met</th></tr>
          {ROWS.map((r, i) => (
            <tr key={r.flag}>
              <td><b>{r.q}</b></td>
              <td className="small">{r.how}</td>
              <td className="mono small">{bars[i][0]}</td>
              <td>{r.result(A)}</td>
              <td><Strip seeds={F.seeds} flag={r.flag} /></td>
              <td><span className={`chip c-${bars[i][1] ? "PASS" : "REJECT"}`}>{bars[i][1] ? "met" : "missed"}</span></td>
            </tr>
          ))}
        </tbody></table></div>
      </section>

      <section>
        <h2>What each stage does, and what it hands on</h2>
        <div className="tw"><table><tbody>
          <tr><th>Stage</th><th>What it does</th><th>Hands on</th></tr>
          {STAGES.map(([s, d, o]) => <tr key={s}><td><b>{s}</b></td><td>{d}</td><td className="small">{o}</td></tr>)}
        </tbody></table></div>
        <p className="small muted" style={{ maxWidth: "80ch" }}>One run is {F.turns} quarterly turns. Each market&apos;s family
          is {F.specs_per_family} candidate signals; over the twenty markets the loop made {num(F.decisions)} trading
          decisions, each with its reasons and the facts behind them.</p>
      </section>

      <section>
        <h2>After costs, and when the cause stops</h2>
        <div className="tiles">
          <div className="tile"><div className="n">{pct(F.median_net, 2)}</div><div className="small muted">median active return after costs, of portfolio value over {F.turns} quarters</div></div>
          <div className="tile"><div className="n">{pct(F.cost_share_of_gross)}</div><div className="small muted">of the gross active return spent on trading (10 bp per leg of a trade, assumed)</div></div>
          <div className="tile"><div className="n">{pct(F.median_net_cause_stops, 2)}</div><div className="small muted">median when the leverage cause stops: the loop withdraws the signals that read it, but not at once; the PM&apos;s rule keeps working</div></div>
        </div>
        <p className="small muted" style={{ maxWidth: "80ch" }}>These are returns in a mock world whose base rate and loss sizes
          are its own parameters. They show that the accounting is complete and that the trading rule pays for
          itself there; they say nothing about a real market.</p>
      </section>

      <section>
        <h2>Who earned it</h2>
        <p className="small muted" style={{ maxWidth: "80ch" }}>Every position belongs to the signal or rule that opened it, and its return and
          costs go to that account. Two that open a position together share it equally; one that arrives later gets nothing
          for it. That is a convention: the accounts say what each source&apos;s positions earned, not what the book would
          lose without that source. Who keeps a position open is not who opened it: a rule&apos;s account includes
          time the signal held the name. Sums are over the {A.seeds} markets, in units of one portfolio value.</p>
        <div className="tw"><table><tbody>
          <tr><th>Source</th><th>Markets with a position</th><th>Above zero after costs</th><th>Median after costs</th><th>Before costs, summed</th><th>Costs, summed</th><th>Costs as a share of the return before costs</th></tr>
          {Object.entries(F.accounts).map(([k, a]: any) => (
            <tr key={k}>
              <td><b>{SOURCE[k] ?? k}</b> <span className="mono small muted">{k}</span></td>
              <td>{a.seeds}</td><td>{a.positive}</td><td>{pct(a.median_net, 2)}</td>
              <td>{a.gross.toFixed(3)}</td><td>{a.cost.toFixed(3)}</td><td>{a.gross > 0 ? pct(a.cost / a.gross) : "n/a"}</td>
            </tr>
          ))}
        </tbody></table></div>
      </section>

      <section>
        <h2>What the Forge reads</h2>
        <p className="small muted" style={{ maxWidth: "80ch" }}>Three families of recipe: financial fields, a spread per issuer and a short
          quarterly update, the last two public at the quarter end, before the financial report. The table lists every recipe approved
          in any market. All of them read the same leverage cause. In an earlier run (system v1.8.0), three more recipes on that cause added
          nothing before costs in the markets where one was already approved (ADR-0040). This run's world has a stronger event cause,
          so its return ({F.gross.toFixed(3)} of portfolio value before costs over the {A.seeds} markets) cannot be set against that run's.</p>
        <div className="tw"><table><tbody>
          <tr><th>Recipe</th><th>Approved, of {A.seeds} markets</th><th>Withdrawn though the cause held</th><th>Withdrawn where the cause stops</th></tr>
          {Object.entries(F.recipes).map(([k, r]: any) => (
            <tr key={k}>
              <td><b>{SOURCE[k] ?? k}</b> <span className="mono small muted">{k}</span></td>
              <td>{r.approved}</td><td>{r.withdrawn}</td><td>{r.withdrawn_cause_stops} of {r.approved_cause_stops}</td>
            </tr>
          ))}
        </tbody></table></div>
      </section>

      <section>
        <h2>The Studio&apos;s teams</h2>
        <p className="small muted" style={{ maxWidth: "80ch" }}>The Studio works on hypotheses, in teams: ordered lists of scripted agents
          from a catalogue of seven. A team without the evaluator before the reporter is refused before anything is registered, and each
          team&apos;s tries are one family for the judge. The first run on practice markets failed this step: the Studio&apos;s rule on the
          real theme passed in 11 of 20. In the 9 markets that turned it down, issuers it flagged were downgraded at 33% to 46% against 3% to 9% otherwise. One theme
          has ten issuers and about eight shocks in the tested years, which is too little evidence for the judge. One setting of the mock
          world was then changed (a shock downgrades an exposed issuer with probability 0.5, not 0.3), the practice markets gave 17 of 20,
          and the markets below were run once. The first run is recorded as a failure and the change as one tuning try (ADR-0041).</p>
        <div className="tw"><table><tbody>
          <tr><th>Team</th><th>Agents, in order</th><th>Tries registered a market</th></tr>
          {Object.entries(F.teams).map(([k, t]: any) => (
            <tr key={k}><td><b>{TEAM[k] ?? k}</b></td><td className="small">{t.agents.map((x: string) => x.replace("-", " ")).join(" → ")}</td><td>{t.trials}</td></tr>
          ))}
        </tbody></table></div>
        <div className="tw"><table><tbody>
          <tr><th>Hypothesis</th><th>Approved, of {A.seeds} markets</th><th>Where the leverage cause stops</th><th>World with no cause</th></tr>
          {Object.entries(F.events).map(([k, e]: any) => (
            <tr key={k}><td><b>{SOURCE[k] ?? "The Studio's rule on the decoy theme"}</b> <span className="mono small muted">{k}</span></td><td>{e.approved}</td><td>{e.approved_cause_stops}</td><td>{e.approved_no_cause}</td></tr>
          ))}
          {Object.entries(F.answers).map(([k, q]: any) => (
            <tr key={k}><td><b>The PM&apos;s question</b> (answered, never traded) <span className="mono small muted">{k}</span></td><td>{q.yes} yes</td><td>{q.yes_cause_stops} yes</td><td>{q.yes_no_cause} yes</td></tr>
          ))}
        </tbody></table></div>
        <p className="small muted" style={{ maxWidth: "80ch" }}>Where the leverage cause stops, the event cause goes on, so the rule is still true there. That world&apos;s history differs after the first turn, and one market that turned the rule down passes it there.</p>
      </section>

      <section className="grid two">
        <div className="card"><h3>What this shows</h3><ul>
          <li>The five stages work as one loop: each stage&apos;s output is read by the next, and the last feeds the first.</li>
          <li>The judge is honest: it finds the planted causes and passes nothing in a world without one.</li>
          <li>Nothing reads the future: every record carries the moment it became known.</li>
          <li>The loop corrects itself: a signal is withdrawn on its own live record.</li>
          <li>The same cause is found from three kinds of input: the spread-change recipe passes in {A.seeds_with_spread_recipe_approved} of {A.seeds} markets and the tone of the quarterly update in {A.seeds_with_tone_recipe_approved}, with no decoy among the passes.</li>
          <li>What a PM knows goes through the same judge as a signal: of the true rule&apos;s {num(F.skills["skill-shock"].insights)} graded
            insights, {pct(F.skills["skill-shock"].hits / F.skills["skill-shock"].insights)} were followed by a downgrade; of the decoy rule&apos;s {num(F.skills["skill-shock-decoy"].insights)}, {pct(F.skills["skill-shock-decoy"].hits / F.skills["skill-shock-decoy"].insights)}.</li>
          <li>Every part of the return has an owner: positions opened by the leverage signal ended above zero after their own costs in {A.seeds_with_factor_account_positive} of {A.seeds} markets, every one in which it was found.</li>
        </ul></div>
        <div className="card"><h3>What it does not show</h3><ul>
          <li>No real data: every number here comes from a simulated market.</li>
          <li>Every agent of the Studio is a script; none is a language model. The team chosen for the PM&apos;s question has the same members as the skill audit: what is picked is the list and the question. The Studio&apos;s rule fires on the same issuers as the PM&apos;s rule after a shock on energy and shares those positions, so its account is not what it added.</li>
          <li>The event cause was made stronger so that this step could pass, after one failed run. The leverage signal was withdrawn although its cause held in {A.seeds_with_factor_suspended} of {A.seeds} markets; the bar is 2.</li>
          <li>The planted causes are strong on purpose; this is a demonstration, not a measure of sensitivity. The event cause lands exactly a year after its shock, which no real market does.</li>
          <li>A rule that still works can lose its approval, and no bar was set for it: the live check withdrew the true rule in {F.skills["skill-shock"].withdrawn} of the {F.skills["skill-shock"].approved} markets that approved it, and the narrowed rule (approved in {F.skills["skill-shock-leverage"].approved} of {A.seeds}) in {F.skills["skill-shock-leverage"].withdrawn}. The Studio&apos;s own rule was withdrawn in none.</li>
          <li>The PM is a script. The PM&apos;s views on single names are graded ({F.views.hits} of {F.views.graded} were followed by a downgrade) and nothing uses the grade yet.</li>
          <li>Retiring a signal is slow: the earliest was turn {F.earliest_stop} of {F.turns}. The rule counts signs, so a cause that weakens but stays positive would be kept; that case was not run.</li>
          <li>In an earlier run (system v1.8.0), more signals on one cause was not more return; that comparison was not repeated in this world. Where the cause stops there are four signals to withdraw instead of one. No signal reads the event cause.</li>
          <li>The cap on a theme ({pct(F.theme_cap, 1)} of the book, half a turn&apos;s turnover) is a convention: in this world a wrong underweight loses only its trading costs, so no loss could size it and the run shows none prevented. It is the only change to the trading rules since the run before (same world, same markets), where the {A.seeds} markets earned 0.780 of portfolio value before costs against {F.gross.toFixed(3)} now, for the same trading costs. The limit scaled a target in {pct(F.capped_turns)} of a market&apos;s turns (median). The check reads the sizes the desk itself reported and the links it was given, so it would not catch either being wrong (ADR-0042).</li>
          <li>The texts are templates read by a word list, which masking cannot change; the masked check is in place for a reader that could recognise a company.</li>
          <li>No signal alone in the book: each account is what that signal&apos;s positions earned beside the other signals and the PM&apos;s rules, under one turnover cap.</li>
          <li>With five recipes on one cause in a family of 27, the judge&apos;s correction for many tries is more lenient for each of them than with two in 22 (ADR-0040 measured one market where that changed the leverage recipe&apos;s verdict). The decoy share is easier to meet for the same reason: it is a share of all passes. The book takes the largest of the approved signals&apos; excesses; nothing combines them.</li>
          <li>Each stage is the thinnest version that makes the loop turn.</li>
        </ul></div>
      </section>

      <section>
        <h3>Reproduce</h3>
        <p><code>uv run python -m flywheel.run --seeds 20 --accept --rings all</code> (about 7 minutes on 8 cores)</p>
        <p className="small muted">Source: <code>{F.source}</code>, from the run of commit <span className="mono">{F.commit}</span>.
          Decisions: ADR-0034 (own judge), ADR-0035 (active return after costs), ADR-0036 (closing the loop), ADR-0037 (stage order and the PM), ADR-0038 (the PM&apos;s rules), ADR-0039 (edge over the average rate, accounts), ADR-0040 (spread and text), ADR-0041 (hypotheses, the catalogue and teams).
          The page shows the run&apos;s own output; nothing is recomputed here.</p>
      </section>
    </>
  );
}
