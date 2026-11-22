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
];

const STAGES: [string, string, string][] = [
  ["1 · Know", "Builds each issuer's context from what was public on the day, and each signal's live record. Digests the PM's notes into rules, links and views, and fires an insight, with its evidence path, wherever a rule applies.", "Context, live record, insights"],
  ["2 · Signal", "Makes each candidate signal's forecast history when asked, and scores every issuer with the signals the Studio has approved. It gives no verdict.", "Forecast histories, downgrade probabilities"],
  ["3 · Explore", "At the first turn, proposes a family of candidate signals and sends every one to the judge; the family size is fixed before judging. Tests the PM's rules the same way, as a family of their own. Each later turn it withdraws a signal or a rule whose live record turned against it.", "Approved signals and rules"],
  ["4 · Invest", "Underweights a name only when the expected loss avoided covers a round trip of trading costs.", "Decisions, with reasons"],
  ["5 · Learn", "A year later, compares each score, decision, insight and PM view with what happened and writes the outcome back.", "Outcomes, back to stage 1"],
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
        <span className="label">Lab Notebook · Flywheel prototype</span>
        <h1>The whole loop runs, on a world where the answer is known</h1>
        <p className="lede">Five stages run as one closed loop: gather what is known, forecast with every candidate signal,
          judge which signals to trust, trade, then check the outcome and feed it back. The prototype runs on a simulated credit market with two planted
          causes (one in the financials beside ten decoy fields, one in market events beside a decoy theme), and a scripted PM
          who states three rules of thumb, so every claim can be checked against the truth.
          {" "}<a href="/flywheel/">How each stage works, with charts →</a></p>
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
          tell a PM&apos;s true rule from a false one, and show the PM nothing that was not yet public.
          It passes {met} of {bars.length}. The world is a mock, so this shows that the machine is built correctly, not that a
          strategy makes money.</p>
      </section>

      <section>
        <h2>{bars.length} questions, each with a bar set before the run</h2>
        <p className="small muted" style={{ maxWidth: "80ch" }}>{A.seeds} simulated markets (seeds 0 to {A.seeds - 1}), run once in this
          configuration; the same seed numbers were the acceptance seeds of earlier versions, whose worlds were different. Each square is one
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
          <div className="tile"><div className="n">{pct(F.median_net_cause_stops, 2)}</div><div className="small muted">median when the leverage cause stops: the loop withdraws that signal, but not at once; the PM&apos;s rule keeps working</div></div>
        </div>
        <p className="small muted" style={{ maxWidth: "80ch" }}>These are returns in a mock world whose base rate and loss sizes
          are its own parameters. They show that the accounting is complete and that the trading rule pays for
          itself there; they say nothing about a real market.</p>
      </section>

      <section className="grid two">
        <div className="card"><h3>What this shows</h3><ul>
          <li>The five stages work as one loop: each stage&apos;s output is read by the next, and the last feeds the first.</li>
          <li>The judge is honest: it finds the planted causes and passes nothing in a world without one.</li>
          <li>Nothing reads the future: every record carries the moment it became known.</li>
          <li>The loop corrects itself: a signal is withdrawn on its own live record.</li>
          <li>What a PM knows goes through the same judge as a signal: of the true rule&apos;s {num(F.skills["skill-shock"].insights)} graded
            insights, {pct(F.skills["skill-shock"].hits / F.skills["skill-shock"].insights)} were followed by a downgrade; of the decoy rule&apos;s {num(F.skills["skill-shock-decoy"].insights)}, {pct(F.skills["skill-shock-decoy"].hits / F.skills["skill-shock-decoy"].insights)}.</li>
        </ul></div>
        <div className="card"><h3>What it does not show</h3><ul>
          <li>No real data: every number here comes from a simulated market.</li>
          <li>The planted causes are strong on purpose; this is a demonstration, not a measure of sensitivity. The event cause lands exactly a year after its shock, which no real market does.</li>
          <li>A rule that still works can lose its approval: the live check withdrew the true rule in {F.skills["skill-shock"].withdrawn} of the {F.skills["skill-shock"].approved} markets that approved it, and the narrowed rule (approved in {F.skills["skill-shock-leverage"].approved} of {A.seeds}) in {F.skills["skill-shock-leverage"].withdrawn}. No bar was set for this.</li>
          <li>The PM is a script. The PM&apos;s views on single names are graded ({F.views.hits} of {F.views.graded} were followed by a downgrade) and nothing uses the grade yet.</li>
          <li>Retiring a signal is slow: the earliest was turn {F.earliest_stop} of {F.turns}. The rule counts signs, so a cause that weakens but stays positive would be kept; that case was not run.</li>
          <li>Each stage is the thinnest version that makes the loop turn.</li>
        </ul></div>
      </section>

      <section>
        <h3>Reproduce</h3>
        <p><code>uv run python -m flywheel.run --seeds 20 --accept</code> (about 90 seconds on 8 cores)</p>
        <p className="small muted">Source: <code>{F.source}</code>, from the run of commit <span className="mono">{F.commit}</span>.
          Decisions: ADR-0034 (own judge), ADR-0035 (active return after costs), ADR-0036 (closing the loop).
          The page shows the run&apos;s own output; nothing is recomputed here.</p>
      </section>
    </>
  );
}
