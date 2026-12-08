// Systematic Credit page: how far agents go. Agents may judge (level 2) and build the book
// (level 3, the target); accounting, costs and limits stay fixed code at every level, and the
// agent's book is judged forward in time because a model's backtest on years it has read is contaminated.
import { Icon, type IconName } from "./Icon";

const LEVELS: [string, string, string, string, string][] = [
  ["1", "Agents operate", "Agents propose, build, run and report strategies through the engine; a person ran the 24 v0 trials by hand.", "Everything that touches money", "next"],
  ["2", "Agents judge inside the signal", "Agents read each issuer's filings, earnings calls and news and score what a ratio cannot see: covenant loopholes, management credibility, refinancing plans, whether a premise still holds. Each score enters the portfolio as a factor.", "Sizing, costs, limits", "planned"],
  ["3", "Agents build the book", "An agent writes a thesis per position (stance, premises, evidence, in the Context Engine's format), proposes entries and exits, and proposes an exit when a premise breaks.", "Risk and cost rails check every proposal: issuer and sector limits, liquidity, trading costs, diversification", "target"],
];

// The usual parts of a systematic investment process, and what each is in the flywheel prototype.
const PARTS: [string, string, string, string][] = [
  ["1", "Universe", "Which bonds may be held: benchmark membership, liquidity, mandate.", "built"],
  ["2", "Alpha model", "One expected view per issuer, from everything the Evaluator approved.", "built"],
  ["3", "Risk model", "The risk each active position adds and where it is concentrated; in credit usually duration times spread, limited by issuer and sector.", "built"],
  ["4", "Cost model", "What each trade costs, from liquidity and size.", "built"],
  ["5", "Portfolio construction", "Views into target weights, trading expected gain against risk and cost under the limits.", "built"],
  ["6", "Execution", "Target weights into trades the market can absorb.", "built"],
  ["7", "Attribution", "The book's return and cost split among the ideas behind each position.", "built"],
];

const PROOF: [IconName, string, string][] = [
  ["trend", "Paper trading from today", "The agent's book runs forward on live data with no money at risk. Slow, but nothing in it was known to the model."],
  ["clock", "After the model's cutoff", "Backtests only on dates after the model's training data ends. A short window, but clean."],
  ["x", "Masked backtests", "Issuer names and dates hidden. Useful, but sector, size and numbers can still identify an issuer, so it is the weakest of the three."],
];

export function CreditAgents() {
  return (
    <>
      <section className="panel k-credit">
        <div><span className="label">Components</span>
          <h2>The seven parts of a systematic process</h2>
          <p className="lede">Whatever the asset class, a systematic process is built from the same parts. Naming them lets
            each be checked on its own.</p></div>
        <ol className="cl-levels">{PARTS.map(([n, h, d, st]) => (
          <li key={n}>
            <span className="kl-l">{n}</span>
            <span><b>{h}</b> <span className={`tg ${st === "built" ? "tg-check" : "tg-led"}`}>{st}</span>
              <span className="fw-d">{d}</span></span>
          </li>
        ))}</ol>
      </section>
    </>
  );
}

// The design behind the components, folded under them on the capability page (ADR-0051).
export function CreditDetail() {
  return (
    <>
      <section>
        <span className="label">The prototype&apos;s parts</span>
        <p>Status is that of the flywheel prototype, where each built part is deliberately simple: an equal-weight
          universe, the largest approved excess over its average rate as the view, a flat cost, a threshold rule in place of an optimizer, a
          turnover cap, and one account per signal and skill, owned by whatever opened the position and summing to the book.
          The risk model is one cap on the weight held against a macro theme: its size is a convention, it caps weight and not risk,
          and on mock data it halved the return without a loss to show for it.</p>
      </section>
      <section className="panel k-credit">
        <div><span className="label">Agent judgement, fixed rails</span>
          <h2>Agents do the analyst&apos;s reasoning; code keeps the discipline</h2>
          <p className="lede">The edge is meant to come from an agent reading every issuer the way an analyst would, which no
            team has the hours for. Accounting, trading costs and limits stay fixed code at every level, and the PM signs off.</p></div>
        <ol className="cl-levels">{LEVELS.map(([n, h, d, fixed, st]) => (
          <li key={n} className={st === "target" ? "target" : ""}>
            <span className="kl-l">L{n}</span>
            <span><b>{h}</b> <span className={`tg ${st === "target" ? "tg-check" : "tg-led"}`}>{st}</span>
              <span className="fw-d">{d}</span>
              <span className="cl-fixed"><Icon name="shield" size={13} />Fixed code: {fixed}</span></span>
          </li>
        ))}</ol>
        <p className="small muted">Built today: the engine (scoring, portfolios, costs), the Evaluator and the trial ledger, so every agent
          trial will be counted. Not built: the agent loop.</p>
      </section>
      <section>
        <span className="label">How it will be judged</span>
        <h2>A model has read how these years ended</h2>
        <p>A language model asked to pick bonds &ldquo;as of 2019&rdquo; already knows which issuers defaulted in 2020, so its backtest
          over years in its training data would look brilliant and mean nothing. The agent&apos;s book is judged in three ways,
          strongest first, against the rules-based book over the same dates; the 24 rejected v0 strategies are the baseline it must beat after costs.</p>
        <div className="kl-kinds">{PROOF.map(([i, h, d]) => (
          <div className="card" key={h}><span className="st-ico"><Icon name={i} size={16} /></span><b>{h}</b><p>{d}</p></div>
        ))}</div>
      </section>
    </>
  );
}
