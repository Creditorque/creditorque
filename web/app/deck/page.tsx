import Link from "next/link";
import { site } from "@/lib/data";
import { capabilities } from "@/lib/capabilities";
import { SHARED, ROLES } from "@/lib/lessons";
import { Icon, type IconName } from "@/components/Icon";
import { Flywheel } from "@/components/Flywheel";
import { Deck } from "@/components/Deck";
import { TrialUnits, Dumbbell, SeedStrip, PFloor, PairBars } from "@/components/DeckCharts";
import { NOTICE, NOTICE_SHORT, REPO, AUTHOR } from "@/lib/disclaimer";
import { BRAND } from "@/lib/brand";
import "./deck.css";

export const metadata = { title: "Slides" };

// The slides (ADR-0053): the gist of CrediTorque in a dozen slides for leadership, PMs and quant
// researchers, then a technical appendix. Every count is read from site.json; every other number
// cites the finding that holds it, and an unknown finding id fails the build. Each title states the
// slide's conclusion, so the titles alone read as the executive summary.
const PDF = "/creditorque-deck.pdf";

const LOOP: [string, IconName, string, string, string][] = [
  ["knowledge", "book", "Know", "Context Engine", "LLMs file every fact with its source and the day it became public"],
  ["signals", "activity", "Signal", "Signal Forge", "Models turn prices, filings and news into forecasts, such as a downgrade"],
  ["studio", "bot", "Test", "Agent Studio", "Agents propose ideas; one referee, in code, approves few"],
  ["credit", "briefcase", "Invest", "Systematic Credit", "Trades approved ideas after costs, within risk limits the PM signs off"],
  ["learn", "refresh", "Learn", "Outcomes", "What happened is graded and feeds the next turn"],
];

function Slide({ n, of, kick, title, k, cls, children }: {
  n: number; of: number; kick: string; title: React.ReactNode; k?: string; cls?: string; children?: React.ReactNode;
}) {
  return (
    <section className={`slide${k ? ` k-${k}` : ""}${cls ? ` ${cls}` : ""}`} id={`s${n}`} aria-label={`Slide ${n} of ${of}`}>
      <div className="sl-in">
        <div className="sl-top"><span className="sl-kick">{kick}</span><span className="sl-n">{n} / {of}</span></div>
        <h2>{title}</h2>
        <div className="sl-body">{children}</div>
        <div className="sl-foot"><span>Credi<b>Torque</b></span><span className="sl-disc">{NOTICE_SHORT}</span><span>creditorque.com</span></div>
      </div>
    </section>
  );
}

export default function DeckPage() {
  const S = site();
  const by = new Set(S.findings.map((f) => f.id));
  // Finding ids cited on a slide, checked against the register.
  const cite = (...ids: string[]) => {
    for (const id of ids) if (!by.has(id)) throw new Error(`deck: unknown finding ${id}`);
    return <span className="sl-cite">{ids.join(" · ")}</span>;
  };
  const F = S.findings.length, fc = S.finding_counts as Record<string, number>;
  const V = S.verdict_counts as Record<string, number>, T = S.trials.length;
  const A = S.flywheel?.acceptance;
  const conds = Object.entries((A?.conditions ?? {}) as Record<string, boolean>);
  const held = conds.filter(([, v]) => v).length, all = conds.length > 0 && held === conds.length;
  const C = capabilities(S);
  const n0 = (x: number) => x.toLocaleString("en-US");
  const OUT: [string, string][] = [["worked", "worked"], ["mixed", "mixed"], ["failed", "failed"], ["caught", "caught by a check"]];
  const lead = (id: string) => ROLES.find((r) => r.id === id)!;

  // Referee trials on public data, by where the strategy came from.
  const SRC: [string, string][] = [["p1", "Factor strategies on bonds"], ["p5", "Strategies an LLM agent proposed"], ["p3", "Forecasts of calls, tenders and redemptions"]];
  const units = SRC.map(([m, label]) => {
    const t = S.trials.filter((x) => x.module === m);
    return { label, pass: t.filter((x) => x.verdict === "PASS").length, reject: t.filter((x) => x.verdict !== "PASS").length };
  });
  // The eight pre-registered factor composites on real bond excess returns, gross against net.
  const comp = S.trials.filter((x) => x.trial_id.startsWith("p1_bonds_composite."))
    .map((x) => ({ gross: x.metrics.gross_sharpe_ann as number, net: x.metrics.sharpe_ann_sqrt_q as number }))
    .sort((p, q) => q.gross - p.gross).map((r, i) => ({ label: `Variant ${i + 1}`, ...r }));
  const allNeg = comp.length > 0 && comp.every((r) => r.gross > 0 && r.net < 0);
  const lost = (fc.failed ?? 0) + (fc.caught ?? 0);
  const pct = (v: number) => `${Math.round(v)}%`;

  const slides: [string, React.ReactNode, string | undefined, string | undefined, React.ReactNode][] = [
    ["In one slide",
      <>AI agents and LLMs in one credit research loop, from what PMs know to tested, traded ideas</>, undefined, "cover",
      <>
        <p className="sl-lede">The AI team runs the loop. Every idea, from a person or an agent, faces one referee, and every attempt is counted. Proven end to end on a simulated market; real bonds are the next test.</p>
        <ol className="sl-chain">{LOOP.map(([k, ic, h]) => <li key={k} className={`k-${k}`}><Icon name={ic} size={18} />{h}</li>)}</ol>
      </>],

    ["Summary", <>The loop AI agents plug into passed every test set in advance on a simulated market; real data is the next test</>, undefined, "summary",
      <>
        <div className="sl-kpis">
          {A && <div><b>{held} / {conds.length}</b><p><strong>Tests passed by the whole loop</strong> on a simulated market with a known answer, {A.seeds} random draws, every bar set before the run.</p></div>}
          {A && <div><b>{A.factor_passed} / {A.seeds}</b><p><strong>Markets where it found the planted cause</strong>, with {A.null_seeds_with_a_pass} false finds where there was none to find.</p></div>}
          <div><b>{V.PASS ?? 0} / {T}</b><p><strong>Strategies the referee passed on public data</strong>; every rejection is kept with its reason.</p></div>
          <div><b>72% → 35%</b><p><strong>Share of gross return lost to trading costs</strong>, after entering only above the break-even of a round trip (simulated). {cite("F82", "F84")}</p></div>
        </div>
        <p className="sl-ask"><Icon name="arrow" size={18} /><span><b>Next:</b> run the same loop on real bonds and news, sized by the number of time periods it needs and judged on return after costs.</span></p>
      </>],

    ["The opportunity", "A credit team’s judgement is its edge; AI lets it keep every fact, test more ideas and build on every result", undefined, undefined,
      <div className="cols-3">
        <div className="card-s"><Icon name="layers" size={22} /><h3>Keep what the team knows</h3><p>PMs know far more than any system holds, in conversations, notes and inboxes. LLMs file each fact with its source and the day it became known.</p></div>
        <div className="card-s"><Icon name="shield" size={22} /><h3>Test more ideas, fairly</h3><p>Agents test more ideas than anyone has time for. One referee counts every attempt, so a real edge stands apart from a lucky one.</p></div>
        <div className="card-s"><Icon name="refresh" size={22} /><h3>Build on every result</h3><p>Each outcome, including what did not work, is kept with its cost, so the team&apos;s next idea starts further ahead.</p></div>
      </div>],

    ["How it works", "LLMs file what the team knows, agents propose ideas, code referees them, and each outcome feeds the next turn", undefined, undefined,
      <>
        <div className="sl-fw">
          <Flywheel id="fw-deck" label="The loop: Know, Signal, Test, Invest, Learn, then back to Know"
            stages={LOOP.map(([k, ic, h, cap]) => ({ icon: ic, title: h, sub: cap, k }))}
            arcs={["facts", "forecasts", "approved ideas", "trades", "outcomes"]}
            hub={<><span className="fw-hub-ico"><Icon name="users" size={18} /></span><b>AI team</b><span>runs the loop; PMs tell, ask and sign off</span></>} />
          <div>
            <ol className="sl-loop-list">{LOOP.map(([k, , h, cap, d], i) => (
              <li key={k} className={`k-${k}`}><span className="fw-n">{i + 1}</span><span><b>{h}</b><span className="sl-cap">{cap}</span><span className="d">{d}</span></span></li>
            ))}</ol>
          </div>
        </div>
      </>],

    ["Who it serves", "AI changes each role’s day: PMs just ask, quants get pre-tested agent ideas, leaders see every attempt and its cost", undefined, undefined,
      <div className="cols-3">
        <div className="card-s"><Icon name="user" size={22} /><h3>Portfolio managers</h3><p>Say what they know in their own words. Get back every fact on a name with its source, an alert when the reason for a position stops holding, and their rules of thumb tested before they move the book.</p></div>
        <div className="card-s"><Icon name="graph" size={22} /><h3>Quant researchers</h3><p>Data as it was known on each day, and one referee for every idea, from people or agents, that counts every attempt, failures included.</p></div>
        <div className="card-s"><Icon name="briefcase" size={22} /><h3>Leadership</h3><p>One record of what was tried, what held and what it earned after costs, inside limits set in advance.</p></div>
      </div>],

    ["Capabilities", "Four AI capabilities take over manual steps of the research day; all run in the prototype, and the Context Engine is live", undefined, undefined,
      <div className="cols-4">{C.map((c) => (
        <div key={c.id} className={`card-s k-${c.id}`}>
          <span className="sl-cap">{c.n} · {c.sub}</span>
          <h3>{c.name}</h3>
          <p>{c.tagline}</p>
          <p className={`sl-status c-${c.status[0]}`}>{c.status[1]}</p>
        </div>
      ))}</div>],

    ["Context Engine · live", "The Context Engine is live: LLMs turn dated news into a graph a PM can search, follow by issuer and rewind to any day", undefined, undefined,
      <>
        <div className="sl-cx">
          <figure>
            <img src="/deck/context-graph.webp" alt="The whole graph: companies, bonds, rating agencies and lenders, linked by the facts the texts stated" />
            <figcaption><b>The whole year.</b> Dots are entities, lines are facts, coloured by topic: ratings, debt, ownership, customers.</figcaption>
          </figure>
          <figure>
            <img src="/deck/context-issuer.webp" alt="One issuer, C67: its rating agencies, customers and bonds lit on the graph, and its timeline of facts with dates" />
            <figcaption><b>One issuer and its history.</b> Two downgrades, an outlook cut tied to a major customer, a new bond; a link a later text contradicted is ended, not erased.</figcaption>
          </figure>
          <ul className="sl-cx-can">
            <li><Icon name="book" size={16} /><span><b>Read</b> a news item or filing; an LLM files each fact with its source quote and date</span></li>
            <li><Icon name="search" size={16} /><span><b>Ask</b> in plain words, such as &ldquo;why was the issuer downgraded?&rdquo;</span></li>
            <li><Icon name="user" size={16} /><span><b>Follow</b> an issuer: what holds now, its timeline, the texts behind it</span></li>
            <li><Icon name="refresh" size={16} /><span><b>Rewind</b> to any day and see only what was known then</span></li>
          </ul>
        </div>
        <p className="sl-note">Captured from creditorque.com/context: a simulated year of bond-market news, names as codes. Anyone may read; a passcode adds text.</p>
      </>],

    ["Discipline", <>Agents generate ideas fast, so the referee is strict: {V.PASS ?? 0} of {T} strategies on public data passed, agent proposals included</>, undefined, undefined,
      <>
        <TrialUnits rows={units} />
        <div className="cols-2 sl-tight">
          <ul className="sl-points">
            <li>Every idea, from a person or an agent, goes through the same Evaluator, with pass bars written down before the run.</li>
            <li>Trading costs are on in every test.</li>
          </ul>
          <ul className="sl-points">
            <li>Every attempt is logged, failures included: the statistics that correct for many tries are only valid if no try is hidden.</li>
          </ul>
        </div>
      </>],

    ["Costs first", allNeg
      ? <>Agents are judged after costs, because on public bond data costs turned all {comp.length} factor strategies from positive to negative Sharpe</>
      : <>Agents are judged after costs, because on public bond data costs decided the factor strategies before the signal did</>, undefined, undefined,
      <div className="cols-2 wide-l">
        <div>
          <p className="ch-key"><span><i className="k-gross" />before costs</span><span><i className="k-net" />after costs</span><span className="muted">annual Sharpe ratio; {comp.length} variants fixed before the run, all rejected</span></p>
          <Dumbbell rows={comp} />
        </div>
        <ul className="sl-points">
          <li>A composite of value, quality, momentum and low risk: long the best fifth of issuers, short the worst, on real bond returns from 2010 to 2025.</li>
          <li>Turnover of 5 to 6.6 times a year cost about 3.5% a year, against a gross spread of about 0.4%. {cite("F20")}</li>
          <li><b>So:</b> every idea is judged after costs, and the prototype trades only above break-even.</li>
        </ul>
      </div>],

    ["Risk", "Risk is controlled before, in and after every trade, within limits the PM signs off and no agent can change", undefined, undefined,
      <div className="cols-3 sl-risk">
        <div className="card-s">
          <span className="sl-cap">Before a trade · model risk</span>
          <h3>An idea must prove itself first</h3>
          <ul>
            <li>Pass bars set before the run; every try counted, so luck cannot pass for skill.</li>
            <li>Decoys and a market with no cause test the referee itself; no fact is read before it was public.</li>
          </ul>
          {A && <p className="sl-risk-n"><b>{A.null_seeds_with_a_pass} / {A.seeds}</b> false finds in markets with no cause</p>}
        </div>
        <div className="card-s">
          <span className="sl-cap">In the book · portfolio risk</span>
          <h3>Limits bound every position</h3>
          <ul>
            <li>Underweights only, at most one name&apos;s weight; at most 5% of the book traded a turn, and only above the break-even of costs.</li>
            <li>Issuers tied to one theme fail together, so a theme is capped at 2.5% of the book.</li>
          </ul>
          {A && <p className="sl-risk-n"><b>{(A.largest_theme_weight * 100).toFixed(1)}%</b> largest theme weight at any turn; the cap halves the return and stays {cite("F97")}</p>}
        </div>
        <div className="card-s">
          <span className="sl-cap">After a trade · live risk</span>
          <h3>A signal that stops working is withdrawn</h3>
          <ul>
            <li>Each signal has its own account after costs; three periods in a row at or below zero withdraw it.</li>
            <li>A first stop rule cut the true signal in 10 of 20 markets; it was caught and replaced. {cite("F83")}</li>
          </ul>
          {A && <p className="sl-risk-n"><b>{A.cause_stops_seeds_with_factor_suspended} / {A.seeds}</b> dead signals withdrawn; a working one by mistake in {A.seeds_with_factor_suspended} / {A.seeds} {cite("F86")}</p>}
        </div>
      </div>],

    ["Proof on a simulated market", all
      ? <>On a simulated market with a known answer, the loop AI agents plug into passed all {conds.length} tests set before the run</>
      : <>The whole loop runs; {conds.length - held} of its {conds.length} tests fail</>, undefined, undefined,
      A ? <div className="cols-2 wide-ch">
        <div className="ch-strips">
          <p className="ch-key"><span><i className="k-on" />runs where it happened</span><span><i className="k-tick" />bar set before the run (≥ 13; ≤ 2 for the last two)</span></p>
          <SeedStrip label="Found the planted cause" n={A.factor_passed} of={A.seeds} bar={13} />
          <SeedStrip label="Beat equal weight after costs" n={A.seeds_with_positive_active_return} of={A.seeds} bar={13} />
          <SeedStrip label="Approved the PM's true rule" n={A.seeds_with_true_skill_approved} of={A.seeds} bar={13} />
          <SeedStrip label="Dropped a dead signal" n={A.cause_stops_seeds_with_factor_suspended} of={A.seeds} bar={13} />
          <SeedStrip label="False find in a no-cause market" n={A.null_seeds_with_a_pass} of={A.seeds} bar={2} bad />
          <SeedStrip label="Approved a decoy rule" n={A.seeds_with_decoy_skill_approved} of={A.seeds} bar={2} bad />
        </div>
        <div className="sl-stats">
          <div><b>{held} / {conds.length}</b><span>tests passed; each bar written down before the run</span></div>
          <div><b>{n0(A.traces.checked)}</b><span>decision traces checked; {A.traces.early} used a fact before it was public</span></div>
          <p className="sl-note">{A.seeds} random draws of a market where the true cause of downgrades is known. This shows the machine works; return on real bonds is the next test. {cite("F80", "F81", "F84")}</p>
        </div>
      </div> : <p>No acceptance run is in the site data.</p>],

    ["Evidence takes time", "AI speeds up ideas, not proof: with fewer than six independent periods no idea can pass, however many bonds", undefined, undefined,
      <div className="cols-2 wide-l">
        <div>
          <span className="sl-cap">Smallest p-value an exact test can reach, by number of periods</span>
          <PFloor marks={[{ k: [3, 4], label: "10-year market" }, { k: [13, 14], label: "20-year market" }]} />
        </div>
        <ul className="sl-points">
          <li>Hundreds of issuers on one date are one observation. The referee counts time periods, so a lucky quarter cannot pass for a cause.</li>
          <li><b>3 or 4 periods:</b> nothing could pass, whatever the effect. {cite("F79")}</li>
          <li><b>13 or 14 periods:</b> the same planted cause was found in 19 of 20 markets. {cite("F80")}</li>
          <li><b>So:</b> a real-data test is sized by the periods it needs, set before it starts. {cite("F96")}</li>
        </ul>
      </div>],

    ["What we learned", <>Building with AI agents: {F} ideas tried and recorded; {lost} failed or were caught by a check, and each left a rule</>, undefined, undefined,
      <div className="cols-2 wide-l">
        <div>
          <div className="sl-bar big" role="img" aria-label={OUT.map(([k, l]) => `${fc[k] ?? 0} ${l}`).join(", ")}>
            {OUT.map(([k]) => <span key={k} className={`o-${k}`} style={{ flexGrow: fc[k] ?? 0 }}>{fc[k] ?? 0}</span>)}
          </div>
          <p className="sl-legend">{OUT.map(([k, l]) => <span key={k}><i className={`o-${k}`} />{fc[k] ?? 0} {l}</span>)}</p>
          <ol className="sl-lessons">{SHARED.map((l) => <li key={l.h}>{l.h}</li>)}</ol>
        </div>
        <div className="sl-roles">
          {[["leadership", "Leadership"], ["engineering", "Engineering"], ["ai", "AI team"]].map(([id, label]) => (
            <div key={id}><span className="sl-cap">{label}</span><p>{lead(id).items[0].h}</p></div>
          ))}
          <p className="small muted">Every lesson with its findings: creditorque.com/lessons</p>
        </div>
      </div>],

    ["Scope of the evidence", "Today the loop and its agents are tested on a simulated market; each next test keeps the same referee and adds real data", undefined, undefined,
      <div className="sl-scope">
        <div className="sl-scope-h"><span>Shown so far</span><span>Next, as the tests grow</span></div>
        {([
          [<><b>The whole loop runs end to end</b> on a simulated market, with the PM and the agents scripted.</>,
            <>The same loop on real bonds and news, with the same referee and pass bars.</>, []],
          [<><b>The referee is strict:</b> on public data it passed {V.PASS ?? 0} of {T} strategies, each rejection kept with its reason.</>,
            <>Cost-aware entry: in simulation it cut the share lost to costs from 72% to 35%.</>, ["F20", "F84"]],
          [<><b>Agents found the planted cause</b> in every simulated market, with no false pass.</>,
            <>Agents tested on years they have not read, so a find counts as discovery.</>, ["F81", "F95", "F36"]],
          [<><b>A ten-year simulated market</b> holds three or four independent test periods.</>,
            <>Longer histories and more markets, so the referee can confirm a finding.</>, ["F79"]],
          [<><b>The Context Engine</b> keeps dates and limits correct under test.</>,
            <>Its extraction accuracy measured on labelled real news.</>, ["F100"]],
        ] as [React.ReactNode, React.ReactNode, string[]][]).map(([now, next, ids], i) => (
          <div key={i} className="sl-scope-r">
            <p>{now}</p>
            <Icon name="arrow" size={16} />
            <p>{next} {ids.length > 0 && cite(...ids)}</p>
          </div>
        ))}
      </div>],

    ["Next test", "The next test: the same AI loop on real bonds and news, sized by time periods and judged on return after costs", undefined, undefined,
      <div className="cols-2">
        <ol className="sl-steps">
          <li><b>Fix the bars first.</b> The referee, the pass bars and the limits are signed off before the test starts.</li>
          <li><b>Size it by time.</b> Enough independent periods to reach a verdict, not more names.</li>
          <li><b>Run the loop on real bonds and news.</b> Measure the Context Engine&apos;s extraction on a labelled sample of real text.</li>
          <li><b>Judge on return after costs</b>, inside the limits, with every attempt counted.</li>
        </ol>
        <div className="card-s sl-try">
          <Icon name="search" size={22} />
          <h3>Try it now</h3>
          <p>The live Context Engine: search a year of simulated bond-market news, follow an issuer&apos;s ratings and lenders, and play the timeline to see what was known on each day.</p>
          <p className="sl-url">creditorque.com/context</p>
        </div>
      </div>],
  ];

  const appx: [string, React.ReactNode, React.ReactNode][] = [
    ["Point in time", A ? <>No agent or rule read a fact before it was public: {n0(A.traces.checked)} decision traces checked, {A.traces.early} early</> : "Every fact keeps the moment it became public",
      <div className="cols-2 wide-l">
        <ul className="sl-points">
          <li><code>available_at</code> on every record: the first moment it could be known (filing acceptance time, data release time).</li>
          <li>A decision at time <i>t</i> reads only rows with <code>available_at ≤ t</code>, through one as-of function, never an ad-hoc date filter.</li>
          <li>A look-ahead check runs on every feature matrix before training or a backtest.</li>
          <li>Caught: the simulated market&apos;s planted cause was first published after its effect; a missing value carried a leak no timestamp could show. {cite("F65", "F47")}</li>
        </ul>
        {A && <div className="sl-stats">
          <div><b>{n0(A.traces.checked)}</b><span>decision traces checked; {A.traces.early} recorded early</span></div>
          <div><b>{n0(A.insights.fired)}</b><span>insights fired; {A.insights.late_records} read a later record</span></div>
        </div>}
      </div>],

    ["The referee's statistics", "The referee corrects for every try, so an agent that tries many ideas cannot pass luck off as skill",
      <ul className="sl-points">
        <li><b>Splits are time-ordered only:</b> purged k-fold with an embargo, or walk-forward; the label horizon sets the purge window.</li>
        <li><b>Deflated Sharpe ratio</b> corrects the best result for the number of trials; <b>PBO</b> estimates the chance that the chosen backtest is overfit. Both need every trial counted.</li>
        <li><b>In the prototype,</b> a sign-flip test on time blocks plus a t-test clustered by issuer, with Benjamini-Hochberg across each closed family. The smallest p-value over <i>k</i> blocks is 1/2<sup><i>k</i></sup>, so fewer than six blocks cannot reach 0.025. {cite("F79", "F80")}</li>
        <li><b>The fallback was written down first:</b> a t-test that missed its decoy limit by two passes was replaced by the rule fixed in advance, not tuned. {cite("F78")}</li>
      </ul>],

    ["Costs first", "Entering only above break-even cut the share of return lost to costs from 72% to 35%",
      <div className="cols-2">
        <ul className="sl-points">
          <li><b>Before:</b> one threshold, a convention. Acting on the scores paid after costs in 17 of 20 markets, but costs took 72% of the gross. {cite("F82")}</li>
          <li><b>Rule:</b> a round trip costs 1% of the position and a downgrade avoided saves 8%, so enter above the base rate plus 12.5 points; holding is free, so exit only below the base rate.</li>
          <li><b>After:</b> one run, no search. 19 of 20 markets ended above zero; the turnover limit never bound. {cite("F84")}</li>
        </ul>
        <PairBars before="One threshold" after="Break-even entry" rows={[
          { label: "Share of gross lost to costs", a: 72, b: 35, max: 80, fmt: pct, better: "lower" },
          { label: "Markets above zero after costs, of 20", a: 17, b: 19, max: 20, fmt: (v) => String(v), better: "higher" },
          { label: "Median return after costs, % of NAV", a: 0.09, b: 0.14, max: 0.16, fmt: (v) => `${v.toFixed(2)}%`, better: "higher" },
        ]} />
      </div>],

    ["Context Engine", "LLMs extract each fact into the Context Engine with its source quote and the time it held",
      <div className="cols-2 wide-l">
        <ol className="sl-stack">
          <li><b>Readers</b> the site&apos;s live page: anyone may read; a passcode adds text</li>
          <li><b>Services</b> search as of a date (built); premise alerts and briefs (designed)</li>
          <li><b>Two stores</b> fact graph (issuers, themes, events and their links) and decision memory (decisions, reasons, outcomes)</li>
          <li><b>Temporal graph</b> Graphiti: each fact has the time it held and the text it came from</li>
          <li><b>Storage</b> FalkorDB, a graph database</li>
        </ol>
        <ul className="sl-points">
          <li>Text pasted in becomes entities and facts; a fact that later stops holding is ended, not deleted.</li>
          <li>A date slider shows what was known on that day, totals and sources included.</li>
          <li>Tested on a real database file with a stand-in for the models; extraction accuracy is the open measure. {cite("F100", "F103")}</li>
        </ul>
      </div>],

    ["LLMs", "The cheapest LLM was also the most accurate, and code checks every quote it returns",
      <div className="cols-2">
        <ul className="sl-points">
          <li>Every extracted fact carries its source quote, and code checks that each value and date appears in it. {cite("F26", "F29")}</li>
          <li>Prompt fixes traded one error for another; the check in code did not.</li>
          <li>Every response is cached on disk, keyed by prompt, input and schema, so a rerun costs nothing.</li>
          <li>The model is chosen on a labelled sample first: 7,100 filings were labelled for $0.38 with no failure. {cite("F43", "F44")}</li>
        </ul>
        <div className="tw"><table className="sl-table">
          <thead><tr><th>Candidate model</th><th>Precision</th><th>Recall</th></tr></thead>
          <tbody>
            <tr><td>Small decision model (chosen)</td><td>0.979</td><td>0.979</td></tr>
            <tr><td>Large general model</td><td>0.976</td><td>0.865</td></tr>
            <tr><td>Small general model</td><td>0.910</td><td>0.740</td></tr>
          </tbody>
        </table><p className="sl-note">Against a reference set two agents agreed on 98% of the time. {cite("F42")}</p></div>
      </div>],

    ["Agent Studio", A ? <>Agents proposed a rule the referee approved in {A.seeds_with_true_event_hypothesis_approved} of {A.seeds} markets, and no decoy passed</> : "Agents propose; the referee decides",
      <div className="cols-2 wide-l">
        {A && <div className="ch-strips">
          <p className="ch-key"><span><i className="k-on" />markets where the referee approved it</span><span><i className="k-tick" />bar set before the run</span></p>
          <SeedStrip label="Studio's event rule" n={A.seeds_with_true_event_hypothesis_approved} of={A.seeds} bar={13} />
          <SeedStrip label="Decoy event rule" n={A.seeds_with_decoy_event_hypothesis_approved} of={A.seeds} bad />
          <SeedStrip label="The PM's true rule of thumb" n={A.seeds_with_true_skill_approved} of={A.seeds} bar={13} />
          <SeedStrip label="A decoy rule of thumb" n={A.seeds_with_decoy_skill_approved} of={A.seeds} bar={2} bad />
          <p className="sl-note">{A.runs_with_four_complete_teams} runs with four complete teams, every trial registered.</p>
        </div>}
        <ul className="sl-points">
          <li>Agents from a catalogue form teams; the Evaluator registers each team before it runs, so every trial is counted. {cite("F95")}</li>
          <li>An LLM idea agent found the planted cause in every market with no false pass. {cite("F81")}</li>
          <li>Next: field names could still hint at the answer, so agents are next judged on years they have not read. {cite("F36")}</li>
        </ul>
      </div>],

    ["The simulated market", "The simulated market is built so a wrong AI answer shows: a decoy, a world with no cause, a cause that stops",
      <div className="cols-2">
        <ul className="sl-points">
          <li>A planted cause drives downgrades; a decoy looks like a cause and is not.</li>
          <li>A world with no cause: anything that passes there is a false find.</li>
          <li>A world where the cause stops: a signal must be withdrawn by its own record.</li>
          <li>{A?.seeds ?? 20} random draws of each; every pass bar fixed before the run.</li>
        </ul>
        <ul className="sl-conds">{conds.map(([c, v]) => (
          <li key={c} className={v ? "ok" : "no"}><Icon name={v ? "check" : "x"} size={14} />{c}</li>
        ))}</ul>
      </div>],

    ["Engineering", "Checks block a bad change, whether a person or an AI coding agent wrote it; a failing check is fixed, never bypassed",
      <ul className="sl-points">
        <li>Every commit that stages code carries a self-critique and three review rounds for that exact change; a hook blocks it otherwise.</li>
        <li>Staged text is scanned before every commit; when the scan fires, the text is rewritten, never the check bypassed.</li>
        <li>A derived file that is stale against its source fails the tests: site data, the findings page.</li>
        <li>The lessons page and these slides fail to build on a finding id that does not exist.</li>
        <li>Refactors must reproduce every number exactly; ideas are added only after. {cite("F88", "F92")}</li>
        <li>Libraries and hosted tiers hide state and limits: pass your own state, bound the size of each write. {cite("F101", "F105")}</li>
      </ul>],

    ["Where the evidence is", "Every number in these slides has a page on the site with its source",
      <div className="tw"><table className="sl-table sl-index">
        <thead><tr><th>What</th><th>Where on creditorque.com</th></tr></thead>
        <tbody>
          <tr><td>Lessons by role, each with its findings</td><td>/lessons</td></tr>
          <tr><td>Prototype results, stage by stage</td><td>/flywheel</td></tr>
          <tr><td>The acceptance tests, one row per condition</td><td>/notebook/flywheel</td></tr>
          <tr><td>All {F} findings, filterable by outcome</td><td>/notebook/journey</td></tr>
          <tr><td>{T} referee trials on public data</td><td>/notebook/trials</td></tr>
          <tr><td>{S.decisions.length} decision records</td><td>/notebook/decisions</td></tr>
          <tr><td>The journal, {S.journal.length} entries</td><td>/notebook/journal</td></tr>
          <tr><td>The live Context Engine</td><td>/context</td></tr>
          {REPO && <tr><td>The code</td><td>{REPO.replace("https://", "")}</td></tr>}
        </tbody>
      </table></div>],
  ];

  const PRE = 2; // the title slide and the disclaimer slide come before the story
  const of = PRE + slides.length + 1 + appx.length;
  return (
    <>
      <section className="brief-head deck-head">
        <span className="label">Slides</span>
        <h1>CrediTorque in {slides.length} slides, with a technical appendix</h1>
        <p className="lede">For leadership, PMs and quant researchers; the appendix is for the quant, AI and engineering teams. Every count is read from the same data as the rest of the site.</p>
      </section>
      <aside className="deck-notice" aria-label="Important notice">
        <span className="label">Important notice</span>
        <dl>{NOTICE.map(([h, d]) => <div key={h}><dt>{h}</dt><dd>{d}</dd></div>)}</dl>
      </aside>
      <Deck pdf={PDF}>
        <Slide n={1} of={of} kick="Slides · an end-to-end research prototype" title={BRAND.name} cls="title">
          <p className="sl-sub">AI for credit research: agents, LLMs and one referee in a single research loop</p>
          <p className="sl-tag">{BRAND.tagline}</p>
          <dl className="sl-meta">
            <div><dt>Author</dt><dd>{AUTHOR}</dd></div>
            <div><dt>Website</dt><dd><a href="https://www.creditorque.com">www.creditorque.com</a></dd></div>
            {REPO && <div><dt>Code</dt><dd><a href={REPO}>{REPO.replace("https://", "")}</a></dd></div>}
            <div><dt>Status</dt><dd>A personal learning project; results from a simulated market; not investment advice</dd></div>
          </dl>
        </Slide>
        <Slide n={2} of={of} kick="Disclaimer" title="A personal learning project, not a product and not investment advice" cls="notice">
          <dl className="sl-notice">{NOTICE.map(([h, d]) => <div key={h}><dt>{h}</dt><dd>{d}</dd></div>)}</dl>
        </Slide>
        {slides.map(([kick, title, k, cls, body], i) => (
          <Slide key={i} n={PRE + i + 1} of={of} kick={kick} title={title} k={k} cls={cls}>{body}</Slide>
        ))}
        <Slide n={PRE + slides.length + 1} of={of} kick="Appendix" title="Technical appendix: how the numbers were produced and checked" cls="divider">
          <ol className="sl-toc">{appx.map(([kick, title], i) => <li key={kick}><b>A{i + 1}</b> {kick}: {title}</li>)}</ol>
        </Slide>
        {appx.map(([kick, title, body], i) => (
          <Slide key={kick} n={PRE + slides.length + 2 + i} of={of} kick={`Appendix A${i + 1} · ${kick}`} title={title}>{body}</Slide>
        ))}
      </Deck>
      <p className="small deck-after">The full story: <Link href="/lessons/">What we learned →</Link> · <Link href="/appendix/">Appendix →</Link></p>
    </>
  );
}
