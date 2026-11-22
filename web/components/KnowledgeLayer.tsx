// Knowledge Engine page: its components (vendor knowledge graph, the team's knowledge layer, the
// context graph, the PM playbook) and what makes it active: theses with monitored premises, triggers, and alerts.
import { Icon, type IconName } from "./Icon";
import { KnowledgeStack } from "./Platform";

const LADDER: [string, string, string][] = [
  ["L0", "Document pile", "Reports and notes scattered; people remember where things are."],
  ["L1", "Searchable", "One index, search and question answering. Where most knowledge tools stop."],
  ["L2", "Structured", "Entities and relationships extracted into a graph, every one with its source."],
  ["L3", "Reasoned", "Stores judgements, not just facts: theses, premises, evidence, counter-evidence, confidence, and how they change."],
  ["L4", "Active", "Watches new information against every premise and alerts the PM with the reason; learns from the PM's feedback."],
];

const TRIGGERS: [IconName, string, string][] = [
  ["alert", "Broken premise", "The thesis assumes the issuer stays BBB; an agency moves its outlook to negative."],
  ["x", "Contradiction", "Management promised to cut leverage last quarter; this quarter it issues debt to buy back stock."],
  ["users", "Peer contagion", "Another issuer in the same sector was just downgraded for the same reason."],
  ["ledger", "Historical analogy", "Today's situation closely resembles a past one that lost money."],
  ["file", "Coverage gap", "Nobody has reviewed the view on a held bond for 90 days."],
];

const CAPTURE: [string, string][] = [
  ["Infer from behaviour", "Trades, position changes and committee notes show what was believed at the time."],
  ["Ask at the moment of decision", "An agent asks three questions: why, what must stay true, what would change your mind."],
  ["Learn from feedback", "The PM rates each alert useful, useless or already known; trigger thresholds adjust."],
  ["Show precedent", "Similar past cases, what was done and how it turned out, draw the reasoning out."],
];

export function KnowledgeLayer() {
  return (
    <>
      <section className="panel k-knowledge">
        <div><span className="label">Components</span>
          <h2>A knowledge layer, with the PM&apos;s playbook on top</h2>
          <p className="lede">Read bottom-up. Three stores: a knowledge graph from a vendor, a knowledge layer the
            AI team builds on it (issuers, macro themes and market events, linked), and a context graph that
            records why decisions were made. On them runs the PM&apos;s playbook: the PM&apos;s own rules, held as data.
            On top, the services that hand the PM an insight or an alert. Each row says what the prototype has.</p></div>
        <KnowledgeStack />
      </section>

      <section>
        <span className="label">Maturity ladder</span>
        <h2>The target is level 4: active</h2>
        <ol className="kl-ladder">{LADDER.map(([l, h, d]) => (
          <li key={l} className={l === "L4" ? "target" : l === "L1" ? "common" : ""}>
            <span className="kl-l">{l}</span><b>{h}</b><span>{d}</span>
            {l === "L1" && <span className="tg tg-led">typical today</span>}
            {l === "L4" && <span className="tg tg-check"><Icon name="check" size={12} />target</span>}
          </li>
        ))}</ol>
      </section>

      <section className="two">
        <div className="card">
          <span className="label">What “active” means: five triggers</span>
          <ul className="kl-trig">{TRIGGERS.map(([i, h, d]) => (
            <li key={h}><span className="st-ico"><Icon name={i} size={16} /></span><span><b>{h}.</b> {d}</span></li>
          ))}</ul>
        </div>
        <div className="card">
          <span className="label">The core record: a thesis</span>
          <pre className="kl-code">{`Thesis {
  issuer, bond, owner          # one owner per thesis
  stance: overweight | neutral | underweight
  claim: "Deleveraging is credible; 30bp of tightening"
  premises: [                  # each one monitored
    { "Net leverage < 3.0x by 2027", metric: net_leverage }
    { "Stays BBB rated", source: ratings } ]
  evidence: [ { quote, doc_id, page, date } ]
  counter_evidence, invalidation_triggers, confidence
  valid_from, valid_to, recorded_at   # when true, when known
  history: [ earlier versions and why they changed ]
}`}</pre>
        </div>
      </section>

      <section>
        <span className="label">Worked example (illustrative)</span>
        <h2>One alert, end to end</h2>
        <ol className="steps three">
          <li><span className="st-ico"><Icon name="bulb" size={18} /></span><span className="st-n">March</span><b>Thesis recorded</b>
            <span>A telecom issuer commits to net leverage of 2.75x by 2027; the PM is overweight its 2032 bonds. Net leverage becomes a monitored premise.</span></li>
          <li><span className="st-ico"><Icon name="alert" size={18} /></span><span className="st-n">Five months later</span><b>Premise breaks</b>
            <span>An 8-K announces a $5bn debt-funded acquisition; leverage rises to about 3.4x. The PM gets an alert citing the 8-K page and the earnings-call passage, plus a similar past deal after which spreads widened about 60bp.</span></li>
          <li><span className="st-ico"><Icon name="approve" size={18} /></span><span className="st-n">Same day</span><b>Decision traced</b>
            <span>The PM keeps the overweight because the acquired cash flows are stable. That reply is stored as a decision trace, with its outcome added later, and comes back as precedent next time.</span></li>
        </ol>
      </section>

      <section>
        <span className="label">The hardest part</span>
        <h2>Capturing what the PM knows but never wrote down</h2>
        <div className="kl-kinds">{CAPTURE.map(([h, d]) => (
          <div className="card" key={h}><b>{h}</b><p>{d}</p></div>
        ))}</div>
        <p className="small muted">Decision traces are tied to outcomes, so a good decision can be told apart from a lucky one.
          The layer gives alerts and evidence; the decision stays with the PM.</p>
      </section>
    </>
  );
}
