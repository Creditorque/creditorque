import Link from "next/link";
import { site } from "@/lib/data";
import { capabilities } from "@/lib/capabilities";
import { PlatformFlywheel, StudioLoop, KnowledgeStack } from "@/components/Platform";
import { Icon, CAP_ICON, type IconName } from "@/components/Icon";

// Home page: the target architecture only. A flywheel the AI team runs for the PM, the
// PM's four touch points, the Knowledge Engine's components, the Studio's inner flywheel, the
// four capabilities and the rules.
// Build status and results live on the capability pages and in the Lab Notebook; the one
// exception is the band under the head, which says that the flywheel has been run end to end.
export default function Overview() {
  const S = site(), C = capabilities(S), F = S.flywheel, A = F?.acceptance;
  const rules: [IconName, string, string][] = [
    ["link", "Every output sourced", "A fact without a quote from its filing is dropped, not shown."],
    ["shield", "Every result evaluated", "One referee for every idea, with every trial counted, failures included."],
    ["alert", "Every risk has a control", "Each capability names its main risks and the control for each."],
    ["approve", "The PM signs off every strategy", "Agents and the team propose; nothing reaches a portfolio without the PM's approval."],
  ];
  const pmTouch: [IconName, string, string, string][] = [
    ["pen", "Provides", "States a rule of thumb, a link or a view on a name. The Knowledge Engine digests each note into a skill, a link or a view, and keeps the note as its source.", "built"],
    ["bulb", "Receives", "Reads insights as they fire: the issuer, the reason, the evidence path and a suggested action.", "built"],
    ["search", "Asks", "Poses a question in the Agent Studio and picks a team. The team returns a verdict with its evidence.", "built"],
    ["approve", "Oversees", "Reads every decision with its reasons, limit checks and cost. Nothing trades without a recorded reason.", "built"],
  ];
  return (
    <>
      <section className="brief-head">
        <span className="label">Architecture · AI-native credit research</span>
        <h1>A research flywheel, run by the AI team, for the PM</h1>
        <p className="lede">
          The AI team operates the platform. The PM tells it what they know, asks it questions,
          reads its insights and signs off strategies. Every turn leaves more knowledge and a longer trial
          record, so the next turn starts further ahead.
        </p>
        <div className="pills">
          <span className="tg tg-led"><Icon name="users" size={13} />Run by the AI team</span>
          <span className="tg tg-pm"><Icon name="user" size={13} />Value for the PM</span>
          <span className="tg tg-check"><Icon name="link" size={13} />Every fact sourced</span>
          <span className="tg tg-sign"><Icon name="ledger" size={13} />Every trial counted</span>
        </div>
      </section>

      {A && (
        <section className="panel">
          <div className="panel-head">
            <div><span className="label">Built and tested · prototype on a mock world</span><h2>A first version of the flywheel already turns, end to end</h2></div>
            <Link href="/flywheel/" className="cap-more">See how it works <Icon name="arrow" size={14} /></Link>
          </div>
          <p>All five stages run as one closed loop on a simulated credit market with two planted causes, ten decoy
            fields and a decoy theme, so each claim can be checked against the truth. A scripted PM states three rules of
            thumb, two true and one false; the loop approves the main true one in {A.seeds_with_true_skill_approved} of {A.seeds} markets and the
            false one in {A.seeds_with_decoy_skill_approved}. It finds the cause, ignores the decoys, never
            reads the future, pays for its trading, and withdraws a signal once its cause stops. It is a thinner
            machine than the target design below: a mock spread and templated text beside the financial fields, a scripted PM, links that are given
            rather than extracted, and a catalogue of seven agents that are all scripts.</p>
          <div className="tiles">
            <div className="tile"><div className="n">{Object.values(A.conditions).filter(Boolean).length} of {Object.keys(A.conditions).length}</div><div className="small muted">acceptance conditions met, bars set before the run</div></div>
            <div className="tile"><div className="n">{A.factor_passed} / {A.seeds}</div><div className="small muted">simulated markets in which it found the real cause</div></div>
            <div className="tile"><div className="n">{A.null_seeds_with_a_pass} / {A.seeds}</div><div className="small muted">false discoveries in markets with no cause</div></div>
            <div className="tile"><div className="n">{A.cause_stops_seeds_with_factor_suspended} / {A.seeds}</div><div className="small muted">withdrew the signal after its cause stopped</div></div>
          </div>
          <p className="small muted">A mock world shows that the machine is built correctly, not that a strategy makes money; it does not use real data yet.</p>
        </section>
      )}

      <section className="panel">
        <div className="panel-head">
          <div><span className="label">The platform</span><h2>One flywheel, five stages</h2></div>
          <div className="key" aria-label="Legend">{C.map((c) => (
            <span key={c.id} className={`key-i k-${c.id}`}><i />{c.name}</span>
          ))}<span className="key-i k-gate"><i />Evaluator</span><span className="key-i k-learn"><i />Outcomes</span></div>
        </div>
        <PlatformFlywheel />
        <p className="small muted"><b>Why it speeds up:</b> each turn adds decision traces and outcomes to the
          context graph and trials to the ledger, so the next idea starts from more context and is judged
          against a longer record. The Evaluator is the one referee: nothing leaves the Studio for the book without its verdict. The ring shows the
          target design; each capability page says what is built, and <Link href="/flywheel/">How it works</Link> shows the version that runs.</p>
      </section>

      <section className="panel">
        <div className="panel-head">
          <div><span className="label">The person in the loop</span><h2>The PM: one role, four touch points</h2></div>
        </div>
        <div className="kl-kinds">{pmTouch.map(([i, h, d, st]) => (
          <div className="card" key={h}><span className="st-ico"><Icon name={i} size={16} /></span>
            <b>{h} <span className={`tg ${st === "built" ? "tg-check" : "tg-led"}`}>{st}</span></b><p>{d}</p></div>
        ))}</div>
        <p className="small muted"><b>One rule:</b> a PM&apos;s insight is a hypothesis until it is tested. The platform stores it and
          shows it at once; it moves the book only after the Evaluator has approved it, and it keeps a track record afterwards
          like any signal. Status is that of the flywheel prototype, where the PM is a script.</p>
      </section>

      <section className="panel k-knowledge">
        <div className="panel-head">
          <div><span className="label">Inside stage 1 · Knowledge Engine</span><h2>A knowledge layer, with the PM&apos;s playbook on top</h2></div>
        </div>
        <KnowledgeStack />
        <p className="small muted">Read from the bottom up. The vendor graph says who is connected to whom; the
          team&apos;s layer links issuers, macro themes and market events; the context graph says why past decisions were
          made; the PM&apos;s playbook turns all three into insights the PM can act on.</p>
      </section>

      <section className="panel k-studio">
        <div className="panel-head">
          <div><span className="label">Inside stage 3 · Autonomous Agent Studio</span><h2>A smaller flywheel inside the big one</h2></div>
        </div>
        <StudioLoop />
        <p className="small muted">The AI team&apos;s workbench, open to the PM&apos;s questions. Agents are picked from a
          catalogue or summoned as a ready-made team; the unit of work is an investment hypothesis. Each failed trial
          goes to the ledger, so the next proposal knows what was already tried.</p>
      </section>

      <section id="capabilities">
        <span className="label">The four capabilities</span>
        <h2>What each one gives the PM, and how it is checked</h2>
        <div className="caps">{C.map((c) => (
          <Link key={c.id} href={`/capabilities/${c.id}/`} className={`cap k-${c.id}`}>
            <span className="cap-top">
              <span className="ax-ico"><Icon name={CAP_ICON[c.id]} size={20} /></span>
              <span className="cap-id"><span className="ax-role">{c.n} · {c.role} · {c.sub}</span><h3>{c.name}</h3></span>
            </span>
            <p className="tag">{c.tagline}</p>
            <span className="ax-pm"><Icon name="user" size={14} /><span><b>For the PM:</b> {c.forPM}</span></span>
            <span className="cap-tags">
              <span className="tg tg-check"><Icon name="shield" size={13} />Checked by {c.evalTag}</span>
              <span className="tg tg-risk"><Icon name="alert" size={13} />{c.riskTag}</span>
            </span>
            <span className="cap-more">Open <Icon name="arrow" size={14} /></span>
          </Link>
        ))}</div>
      </section>

      <section>
        <span className="label">Design rules</span>
        <h2>Four rules the architecture enforces</h2>
        <ol className="rules3">{rules.map(([i, h, d]) => (
          <li key={h}><span className="st-ico"><Icon name={i} size={18} /></span><b>{h}</b><span>{d}</span></li>
        ))}</ol>
      </section>
    </>
  );
}
