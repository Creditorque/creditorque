// The three diagrams of the target design: the platform flywheel, the Autonomous Agent Studio's
// inner flywheel with its components, and the Knowledge Engine's component stack (read bottom-up).
// The AI team operates all of it; the PM provides notes, asks questions, reads insights
// and signs off.
import { Flywheel } from "./Flywheel";
import { Icon, type IconName } from "./Icon";

export function PlatformFlywheel() {
  const list: [string, string, string, string, string?][] = [
    ["knowledge", "Know", "Knowledge Engine", "A knowledge layer linking issuers, macro themes and market events; the PM's skills held as data and run on it; the context graph of past decisions.", "Provides notes; receives insights and alerts"],
    ["signals", "Signal", "Signal Forge", "Makes any signal on its list, primarily from bond time series and unstructured data, each with its forecast history. It gives no verdict.", "Scores for names held or under review"],
    ["studio", "Explore", "Autonomous Agent Studio", "A catalogue of agents and ready-made teams that generate, test and evaluate investment hypotheses, with the two engines as their tools (smaller loop below). Only what passes the Evaluator, a referee the proposer cannot overrule, leaves the Studio.", "Poses a question, picks a team"],
    ["credit", "Invest", "Systematic Credit", "Universe, alpha, risk, cost, construction, execution, attribution: agents build the book from approved signals and skills; fixed code enforces costs and limits on every proposal.", "Signs off each strategy and its limits"],
    ["learn", "Learn", "Outcomes", "What happened (returns, calls, downgrades) and what the PM decided, recorded as decision traces and credited to the idea behind each position.", "Decisions and alert ratings feed back"],
  ];
  return (
    <div className="fw-wrap">
      <Flywheel id="fw-main" label="Platform flywheel: Know, Signal, Explore, Invest, Learn, then back to Know"
        stages={[
          { icon: "book", title: "Know", sub: "Knowledge Engine", k: "knowledge", href: "/capabilities/knowledge/" },
          { icon: "activity", title: "Signal", sub: "Signal Forge", k: "signals", href: "/capabilities/signals/" },
          { icon: "bot", title: "Explore", sub: "Agent Studio", k: "studio", href: "/capabilities/studio/" },
          { icon: "briefcase", title: "Invest", sub: "Systematic Credit", k: "credit", href: "/capabilities/credit/" },
          { icon: "refresh", title: "Learn", sub: "Outcomes", k: "learn" },
        ]}
        arcs={["facts, links, insights", "forecasts for any recipe",
          "approved signals and skills only", "trades, P&L, PM decisions", "outcomes, decision traces"]}
        hub={<><span className="fw-hub-ico"><Icon name="users" size={20} /></span><b>AI team</b>
          <span>runs every turn</span><span className="tg tg-check"><Icon name="shield" size={12} />Evaluator referees</span><span className="tg tg-pm"><Icon name="user" size={12} />PM: provides, asks, signs off</span></>} />
      <ol className="fw-list">{list.map(([k, h, cap, d, pm], i) => (
        <li key={h} className={`k-${k}`}>
          <span className="fw-n">{i + 1}</span>
          <span><b>{h}</b> <span className="ax-role fw-cap">{cap}</span><span className="fw-d">{d}</span>
            {pm && <span className="tg tg-pm"><Icon name="user" size={12} />PM: {pm}</span>}</span>
        </li>
      ))}</ol>
    </div>
  );
}

export function StudioLoop() {
  const parts: [IconName, string, string, boolean][] = [
    ["users", "Agent catalogue", "Seven capabilities to pick and combine: Idea, Knowledge Retriever, Event Reader, Signal Builder, Analyst, Evaluator, Reporter. On mock data, all seven are scripts.", true],
    ["layers", "Predefined teams", "Signal Search, Event Impact Study and Skill Audit, ready for common tasks. A hand-picked team is valid only with the Evaluator in it. On mock data, with scripted agents.", true],
    ["link", "Tools", "Agents call the Knowledge Engine, the Signal Forge and the point-in-time data layer.", true],
    ["ledger", "Experiment ledger", "Every trial logged before it is tested, failures included; the next proposal reads it.", true],
    ["book", "Skills library", "Reusable procedures (fetch data, extract facts, validate, journal) that agents run the same way each time.", true],
    ["clock", "Budget and scheduler", "Runs on request or overnight, each with a cap on compute and number of trials.", false],
    ["approve", "Exit gate", "Only work that passed the Evaluator and the team's review leaves the Studio.", true],
  ];
  return (
    <div className="fw-wrap fw-wrap-sm">
      <Flywheel id="fw-studio" small label="Studio flywheel: Propose, Build, Test, Report, Remember, then back to Propose"
        stages={[
          { icon: "bulb", title: "Propose", sub: "Idea agent", k: "studio" },
          { icon: "code", title: "Build", sub: "Signal Builder, Analyst", k: "studio" },
          { icon: "shield", title: "Test", sub: "Evaluator, independent", k: "gate" },
          { icon: "pen", title: "Report", sub: "Reporter agent", k: "studio" },
          { icon: "ledger", title: "Remember", sub: "Ledger, skills", k: "studio" },
        ]}
        arcs={["hypothesis, logged first", "evidence and forecasts", "verdict with reasons", "answer with sources", "what failed and why"]}
        hub={<><span className="fw-hub-ico"><Icon name="users" size={18} /></span><b>Team and PM</b><span>ask, pick a team, review</span></>} />
      <div className="sl-parts">{parts.map(([i, h, d, built]) => (
        <div key={h} className="sl-part">
          <span className="st-ico"><Icon name={i} size={16} /></span>
          <span><b>{h}</b> <span className={`tg ${built ? "tg-check" : "tg-led"}`}>{built ? "built" : "planned"}</span><span className="fw-d">{d}</span></span>
        </div>
      ))}</div>
    </div>
  );
}

type Layer = { icon: IconName; name: string; owner: string; ownerCls: string; status: string; text: string; chips: string[] };

// Top to bottom in the markup; read bottom-up: sources, the three knowledge stores, the PM's
// playbook that runs on them, then what they serve.
const LAYERS: Layer[] = [
  { icon: "search", name: "Services", owner: "for Studio agents and the PM", ownerCls: "tg-pm", status: "alerts built, too noisy",
    text: "What the engine does with the stores below.", chips: ["Actionable insights", "Search and Q&A with sources", "Premise monitor and alerts", "Briefs where every fact cites its filing"] },
  { icon: "pen", name: "PM playbook", owner: "the PM provides", ownerCls: "tg-pm", status: "runs in the flywheel prototype, with a scripted PM",
    text: "The PM's rules of thumb held as data: each skill has a trigger, a condition and a suggested action, and fires insights on the layer below. A skill is tested by the Evaluator before its insights may trade.",
    chips: ["Skills", "Views on a name", "Evidence paths", "Each skill's hit rate"] },
  { icon: "clock", name: "Context graph", owner: "grows with every turn", ownerCls: "tg-led", status: "planned: decision records kept",
    text: "Why things were decided: each decision linked to the facts, thesis, people, rule and outcome behind it, searchable as precedent.",
    chips: ["Decision traces", "Thesis history", "Outcomes", "Alert ratings"] },
  { icon: "layers", name: "Knowledge layer", owner: "the AI team builds", ownerCls: "tg-sign", status: "facts built; themes, events and links run in the flywheel prototype; theses designed",
    text: "Issuers, macro themes and market events linked into structured intelligence, every item with its source and the day it became public.",
    chips: ["Sourced facts", "Macro themes", "Market events", "Links: exposed to, hits", "Theses and premises"] },
  { icon: "graph", name: "Knowledge graph", owner: "via vendor", ownerCls: "tg-led", status: "a public-data stand-in",
    text: "Who is connected to whom, bought and kept current by a data vendor; the team's facts attach to its identifiers.",
    chips: ["Issuers and parents", "Subsidiaries", "Bonds", "Guarantees", "Ratings"] },
  { icon: "database", name: "Sources", owner: "inputs", ownerCls: "tg-led", status: "",
    text: "Where knowledge enters.", chips: ["Filings and news", "Vendor data", "PM notes and decisions", "Outcomes from the flywheel"] },
];

export function KnowledgeStack() {
  return (
    <ol className="ks" aria-label="Knowledge Engine components, read from the bottom up">
      {LAYERS.map((l, i) => (
        <li key={l.name} className={`ks-row${i === 0 ? " ks-0" : i === LAYERS.length - 1 ? " ks-4" : ""}`}>
          <span className="ks-id"><span className="st-ico"><Icon name={l.icon} size={16} /></span>
            <span><b>{l.name}</b><span className={`tg ${l.ownerCls}`}>{l.owner}</span></span></span>
          <span className="ks-body"><span className="fw-d">{l.text}</span>
            <span className="ks-chips">{l.chips.map((c) => <span key={c} className="ks-chip">{c}</span>)}</span>
            {l.status && <span className="ks-st">Prototype: {l.status}</span>}</span>
        </li>
      ))}
    </ol>
  );
}
