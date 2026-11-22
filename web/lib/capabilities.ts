// The four capabilities: one entry point, two engines, one outlet. Each carries its own
// evaluation and risk assessment. Every number is read from the exported reports.
/* eslint-disable @typescript-eslint/no-explicit-any */
import type { Site } from "./data";
import { fmt, num, pct } from "./format";

export type Capability = {
  id: string; n: number; role: string; name: string; sub: string; tagline: string; gets: string;
  evalTag: string; riskTag: string; proof: string; status: [string, string];
  problem: string; delivers: string[]; how: string[];
  evals: [string, string][]; risks: [string, string, string][]; evidence: [string, string][];
  limit: string; next: string[]; links: [string, string][];
  // What the portfolio manager, whom the platform serves, gets from the capability.
  forPM: string;
};

export function evidence(S: Site) {
  // p3: event rate in the highest and lowest score tenth of the gradient-boosting model
  const M3 = S.p3?.model, dec: number[] = M3?.decile_event_rate?.gbm || [];
  // p4: extraction size, checked precision over all fact kinds, peers that also alerted
  const X4 = S.p4?.extraction, P4 = S.p4?.precision?.table?.find((r: any) => r.kind === "all"), O4 = S.p4?.replay?.others;
  // p2: planted-flaw cases caught and clean cases passed, over all demo seeds
  const cases: any[] = S.p2_demo?.cases || [];
  const cheats = cases.filter((c: any) => c.expected === "REJECT"), clean = cases.filter((c: any) => c.expected === "PASS");
  // p1: every factor trial, its best gross and best net Sharpe ratio
  const T1: any[] = S.p1?.table || [];
  const best = (k: string) => (T1.length ? Math.max(...T1.map((r: any) => r[k])) : null);
  return {
    top: pct(dec[9]), avg: pct(M3?.event_rate_test), bottom: pct(dec[0]),
    facts: num(X4?.items_kept), docs: num(X4?.documents), issuers: num(X4?.issuers), prec: pct(P4?.precision),
    peersAlert: num(O4?.issuers_with_alert?.any_relevant), peers: num(O4?.n),
    caught: cheats.filter((c: any) => c.verdict === "REJECT").length, cheats: cheats.length,
    passed: clean.filter((c: any) => c.verdict === "PASS").length, clean: clean.length,
    cleanInc: clean.filter((c: any) => c.verdict === "INCONCLUSIVE").length, cleanRej: clean.filter((c: any) => c.verdict === "REJECT").length,
    returned: num(X4?.items_returned), dropped: num(X4?.items_dropped_quote_not_found), flagged: num(X4?.items_value_not_in_quote),
    p3verdict: fmt(M3?.skill?.gbm?.verdict),
    trials: num(S.trials.length), rejected: num(S.verdict_counts.REJECT || 0),
    p1n: T1.length, p1rej: T1.filter((r: any) => r.verdict === "REJECT").length,
    gross: fmt(best("gross SR")), net: fmt(best("net SR")),
  };
}


export function capabilities(S: Site): Capability[] {
  const e = evidence(S);
  return [
    { id: "studio", n: 1, role: "Workbench", name: "Autonomous Agent Studio", sub: "AI team only",
      tagline: "Summon a team of agents. Get back only what survives testing.",
      gets: "The AI team states an idea; agents plan, build, test and report; only what passes goes on toward the PM.",
      evalTag: "planted flaws caught", riskTag: "false discoveries → every trial counted",
      proof: `${e.caught} of ${e.cheats} planted flaws caught`, status: ["mixed", "Evaluator built, orchestration planned"],
      problem: "Research output is capped by analyst hours, and simply generating more ideas only generates more false positives. Agents are useful only if every result they bring back has been tested and can be audited.",
      delivers: ["The AI team's workbench for research: summon agents to test an idea, explain a spread move or prototype a signal. The PM does not use it directly.",
        "A small flywheel of agents with fixed roles: Idea proposes, Builder writes the code, Evaluator judges, Reporter writes up with sources, and the ledger and skills library remember what was tried.",
        "Two modes: on request, or scheduled overnight with a morning list of what was tried and what passed.",
        "Agents call the Knowledge Engine and the Signal Forge as their tools."],
      how: ["The AI team sets a goal and budget", "Idea agent proposes; Builder writes the code", "Evaluator judges every result", "Reporter writes up; ledger and skills remember", "Passed work goes on as a signal, alert or strategy"],
      evals: [["Evaluator catches planted flaws (hindsight, missing companies, leaked answers, best-of-many picks)", `${e.caught} / ${e.cheats} caught`],
        ["Evaluator passes a clean strategy", `${e.passed} / ${e.clean} passed, ${e.cleanInc} inconclusive, ${e.cleanRej} rejected`],
        ["Agent success rate on a fixed set of benchmark research tasks", "next"],
        ["Cost and time per agent run", "next"]],
      risks: [["False discoveries: agents try many ideas and one looks good by luck", "Every trial is logged before testing, failures included, and the Evaluator discounts for the number of tries (Deflated Sharpe, PBO)", "built"],
        ["The proposer grades its own work", "The Evaluator is a separate module with fixed rules; the code that proposes cannot change its verdict", "built"],
        ["An agent acts beyond its remit", "Tiered permissions; nothing delivered or deployed without a person's approval", "planned"],
        ["Runaway cost", "A budget cap on every run", "planned"]],
      evidence: [[`${e.caught} / ${e.cheats}`, "planted flaws caught by the Evaluator"], [`${e.rejected} / ${e.trials}`, "real ideas rejected so far, each with its reason on record"],
        ["agent-built", "this lab was itself built by coding agents with shared skills (fetch, extract, validate, journal) and reviewer agents, under the same rules"]],
      limit: "The Evaluator runs; the orchestration that lets the AI team summon a team of agents is not built yet.",
      next: ["A first research agent with a fixed budget of hypotheses, all judged by the Evaluator.", "A benchmark of research tasks to score agents before they are trusted."],
      forPM: "Nothing to operate: the PM never uses the Studio. What it gives the PM is the work that survived testing, delivered as a new signal, alert or strategy with its trial count.",
      links: [["/notebook/p2/", "Technical page: the Evaluator demonstration"], ["/notebook/trials/", "Every trial and its verdict"]] },
    { id: "knowledge", n: 2, role: "Engine", name: "Knowledge Engine", sub: "Graphs and knowledge layer",
      tagline: "An investment notebook that reads the news: what the PM believes, why, and when to change their mind.",
      gets: "Sourced issuer facts, the PM's theses with the premises they rest on, and an alert when a premise breaks.",
      evalTag: "fact precision", riskTag: "invented facts → no source, no fact",
      proof: `${e.facts} facts, ${e.prec} correct`, status: ["mixed", "prototype, alerts too noisy"],
      problem: "No one can read every filing across a universe, and the PM's best judgement lives in their head, never written down. A searchable document store only answers what was written; it cannot tell the PM that the reason they bought a bond stopped holding. And an AI answer that cannot be traced to its source is not usable in a credit committee.",
      delivers: ["Buy: a vendor knowledge graph of issuers, parents and subsidiaries, bonds, guarantees and ratings; the team's facts attach to its identifiers.",
        "Build: debt, maturities, covenants and management commitments as facts, each with the quote it came from, linked by issuer.",
        "Build: the PM's theses as records: the stance on each bond, the premises it rests on (each one measurable), the evidence and counter-evidence, and what would change the view.",
        "Grow: a context graph of decision traces: every decision linked to its facts, thesis, people, rule and later outcome, searchable as precedent.",
        "Build: the PM's way of reading a filing, written down as a skill an agent can run.",
        "Act: watch new filings and news against every premise; when one breaks, alert the PM with the evidence and similar past cases.",
        "Act: answer questions and draft committee briefs, every sentence with its source."],
      how: ["Read each filing", "Extract facts with a quote", "Drop any fact whose quote is not in the filing", "Check new facts against the PM's thesis premises", "Alert, brief or answer, with sources"],
      evals: [["Fact precision against a hand-checked sample", `${e.prec}`],
        ["Facts dropped because their quote is not in the filing", `${e.dropped} of ${e.returned} returned`],
        ["Facts flagged because the number is not in the quote", `${e.flagged} flagged`],
        ["Alert precision: alerts that single out the issuer at risk", `weak: ${e.peersAlert} of ${e.peers} comparison issuers also alerted`],
        ["Skills agree with the PM's past decisions on historical cases", "next"]],
      risks: [["Invented facts", "A fact whose quote is not found in its filing is dropped", "built"],
        ["Misread numbers", "A number not found in its quote is flagged; a hand-checked sample measures precision", "built"],
        ["Alert fatigue: too many alerts, so real ones are ignored", "A minimum alert precision before alerts reach the PM", "planned"],
        ["A skill drifts from how the PM actually judges", "Replay skills on past cases and have the PM correct them", "planned"],
        ["The team's know-how leaks", "Access control on skills and decision memory", "planned"],
        ["A thesis goes stale with nobody updating it", "Each thesis has one owner; a coverage-gap trigger fires after 90 days without review", "planned"],
        ["Material non-public information mixes with public data", "Restricted sources walled off and tagged on every fact", "planned"]],
      evidence: [[e.facts, `facts from ${e.docs} filings of ${e.issuers} issuers`], [e.prec, "of facts correct in a hand-checked sample"],
        [num(S.decisions.length), "decision records kept with their reasons: a first form of decision memory"]],
      limit: `The alerts fire too often (${e.peersAlert} of ${e.peers} comparison issuers also alerted), so the engine is not yet ready to act on its own. PM know-how has not been distilled into skills yet.`,
      next: ["Rank alerts by severity and set a precision floor.", "Distil one PM workflow into a skill and replay it on past cases.", "Link issuer facts to macro themes such as rates and refinancing walls."],
      forPM: "An alert when the reason behind a position stops holding, with the evidence and similar past cases; briefs where every fact cites its filing.",
      links: [["/notebook/p4/", "Technical page: extraction, precision, replay"]] },
    { id: "signals", n: 3, role: "Engine", name: "Signal Forge", sub: "Predictive signals",
      tagline: "See credit moves before the market prices them.",
      gets: "Signals forged from bond data, filings and the Knowledge Engine, each tested forward in time.",
      evalTag: "out-of-sample lift", riskTag: "overfitting → trials counted, look-ahead blocked",
      proof: `top tenth: ${e.top} vs ${e.avg} average`, status: ["worked", "prototype passed evaluation"],
      problem: "Calls, tenders, downgrades and spread moves reprice bonds, and most portfolios learn about them from the announcement. Signals that look predictive in a backtest often only used information that was not yet public.",
      delivers: ["A probability per issuer for the next six months, recalculated each quarter.", "Probabilities that mean what they say (calibrated), checked against a simple history-based baseline.",
        "Only data public at the time, checked automatically before any model trains.", "First signal family: issuer actions (calls, redemptions, tenders). Next: downgrades and spread moves."],
      how: ["Label past events", "Build features from data known at the time", "Train and test forward in time only", "Score against the baseline, then the Evaluator"],
      evals: [["Event rate in the top tenth of scores, out of sample", `${e.top} vs ${e.avg} average, ${e.bottom} bottom tenth`],
        ["Evaluator verdict (purged walk-forward test, skill interval)", e.p3verdict],
        ["Look-ahead check on the feature matrix", "enforced: the run stops if any feature was not yet public"],
        ["Text signals tested with names and dates masked", "next"]],
      risks: [["Overfitting: a signal found by trying many variants", "Every variant counts as a trial, registered with its expectations before testing", "built"],
        ["Look-ahead: data not yet public at the time", "Point-in-time joins and an automatic look-ahead check", "built"],
        ["An AI model that already knows the outcome from its training", "A masked variant with names and dates hidden must also work", "planned for text signals"],
        ["The signal fades after launch", "Live monitoring against its test-period skill", "planned"]],
      evidence: [[e.top, `of the issuers ranked in the top tenth had an event, against ${e.avg} on average and ${e.bottom} in the bottom tenth`], [e.p3verdict, "verdict from the Evaluator"]],
      limit: "One signal family so far. The edge is modest and comes mostly from an issuer's own event history; balance-sheet data adds a little. Text signals are not in yet.",
      next: ["Add filing-text signals from the Knowledge Engine.", "Extend the same machinery to downgrades and spread moves."],
      forPM: "Sees the probability of a call, tender or downgrade for every name held or under review, before the announcement.",
      links: [["/notebook/p3/", "Technical page: skill, calibration, diagnostics"]] },
    { id: "credit", n: 4, role: "Outlet", name: "Systematic Credit", sub: "Agent judgement, fixed rails",
      tagline: "Agents reason about every issuer; code enforces costs and limits on every trade.",
      gets: "A book built by agents from passed signals and theses, checked by fixed risk and cost rails, approved by the PM.",
      evalTag: "Sharpe after costs", riskTag: "trading costs → costs on by default",
      proof: `${e.p1rej} of ${e.p1n} strategies rejected`, status: ["mixed", "prototype, no edge after costs"],
      problem: "A factor that shines on paper often vanishes once trading costs and turnover are counted, and the classic factors on public data did not survive them. The judgement that might (reading covenants, management, refinancing plans) takes analyst hours no team has for a whole universe. And a language model's backtest over years it has read is contaminated by hindsight.",
      delivers: ["Built: factor portfolios (value, quality, momentum, low risk), trading costs on by default, walk-forward tests, gross and net side by side.",
        "Level 1: agents propose, build, run and report strategies through the engine.",
        "Level 2: agent judgements on filings, calls and news (covenants, management credibility, refinancing) enter as factors.",
        "Level 3 (target): an agent writes a thesis per position and proposes entries and exits; a broken premise proposes an exit.",
        "At every level: accounting, costs and limits are fixed code; the PM signs off the book's rules and limits."],
      how: ["Agents score issuers and propose positions, each with a thesis", "Fixed code checks limits, liquidity and costs", "Evaluator judges; agent books are judged forward in time", "The PM approves the rules and limits"],
      evals: [["Best Sharpe ratio before costs", e.gross], ["Best Sharpe ratio after costs", e.net],
        ["Strategies rejected by the Evaluator", `${e.p1rej} / ${e.p1n}`], ["Turnover, capacity and drawdown", "next"],
        ["Agent book vs rules-based book, paper-traded forward after costs", "next"]],
      risks: [["Trading costs and illiquid bonds erase the edge", "Costs on by default; zero-cost runs must be labelled", "built"],
        ["Concentration in a few issuers", "Position and issuer limits", "planned"],
        ["A model drifts in live trading", "Pre-trade risk checks and a switch to turn a strategy off", "planned"],
        ["Hindsight: a language model knows how the backtest years ended", "Agent books judged by paper trading forward and on dates after the model's cutoff; masked backtests only as a weak check", "planned"],
        ["An agent proposes a trade beyond its remit", "Every proposal passes fixed risk and cost rails; the PM approves rules and limits", "planned"],
        ["Agents search until something looks good", "Every agent trial is logged in the ledger and discounted by the Evaluator", "built"]],
      evidence: [[e.gross, "best Sharpe ratio before costs"], [e.net, "best Sharpe ratio after costs: the small edge does not survive trading"]],
      limit: "The machinery works; the classic factors on public data did not beat their costs, so nothing ships. That honest no is the cost discipline working.",
      next: ["Level 1: an agent loop that runs the engine within a trial budget.", "Start a paper-traded agent book against the rules-based book.", "Better cost models from dealer quotes."],
      forPM: "Approves the book's rules and limits once, then reviews flagged exits, each with its thesis and the premise that broke.",
      links: [["/notebook/p1/", "Technical page: factor results and costs"]] },
  ];
}
