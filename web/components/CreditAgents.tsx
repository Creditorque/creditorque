// Systematic Credit page: how far agents go. Agents may judge (level 2) and build the book
// (level 3, the target); accounting, costs and limits stay fixed code at every level, and the
// agent's book is judged forward in time because a model's backtest on years it has read is contaminated.
import { Icon, type IconName } from "./Icon";

const LEVELS: [string, string, string, string, string][] = [
  ["1", "Agents operate", "Agents propose, build, run and report strategies through the engine; a person ran the 24 v0 trials by hand.", "Everything that touches money", "next"],
  ["2", "Agents judge inside the signal", "Agents read each issuer's filings, earnings calls and news and score what a ratio cannot see: covenant loopholes, management credibility, refinancing plans, whether a premise still holds. Each score enters the portfolio as a factor.", "Sizing, costs, limits", "planned"],
  ["3", "Agents build the book", "An agent writes a thesis per position (stance, premises, evidence, in the Knowledge Engine's format), proposes entries and exits, and proposes an exit when a premise breaks.", "Risk and cost rails check every proposal: issuer and sector limits, liquidity, trading costs, diversification", "target"],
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
