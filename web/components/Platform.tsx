// The three diagrams of the target design: the platform flywheel, the Autonomous Agent Studio's
// inner flywheel with its components, and the Knowledge Engine's component stack (read bottom-up).
// The AI team operates all of it; the PM touches three stages lightly and gets the value.
import { Flywheel } from "./Flywheel";
import { Icon, type IconName } from "./Icon";

export function PlatformFlywheel() {
  const list: [string, string, string, string, string?][] = [
    ["knowledge", "Know", "Knowledge Engine", "The vendor knowledge graph, the knowledge layer the team builds, and the context graph of past decisions.", "Premise alerts and sourced briefs"],
    ["studio", "Explore", "Autonomous Agent Studio", "The AI team sets goals; agents propose, build and test ideas in their own smaller loop (below). Only what passes the Evaluator, a referee the proposer cannot overrule, leaves the Studio."],
    ["signals", "Signal", "Signal Forge", "Passed signals score every issuer each quarter: the probability of a call, tender or downgrade.", "Scores for names held or under review"],
    ["credit", "Invest", "Systematic Credit", "Agents build the book from passed signals and theses; fixed code enforces costs, limits and liquidity on every proposal.", "Signs off each strategy and its limits"],
    ["learn", "Learn", "Outcomes", "What happened (returns, calls, downgrades) and what the PM decided, recorded as decision traces.", "Decisions and alert ratings feed back"],
  ];
  return (
    <div className="fw-wrap">
      <Flywheel id="fw-main" label="Platform flywheel: Know, Explore, Signal, Invest, Learn, then back to Know"
        stages={[
          { icon: "book", title: "Know", sub: "Knowledge Engine", k: "knowledge", href: "/capabilities/knowledge/" },
          { icon: "bot", title: "Explore", sub: "Agent Studio", k: "studio", href: "/capabilities/studio/" },
          { icon: "activity", title: "Signal", sub: "Signal Forge", k: "signals", href: "/capabilities/signals/" },
          { icon: "briefcase", title: "Invest", sub: "Systematic Credit", k: "credit", href: "/capabilities/credit/" },
          { icon: "refresh", title: "Learn", sub: "Outcomes", k: "learn" },
        ]}
        arcs={["context: graph, facts, precedent", "passed signals only, every trial counted",
          "issuer probabilities", "trades, P&L, PM decisions", "decision traces, alert ratings"]}
        hub={<><span className="fw-hub-ico"><Icon name="users" size={20} /></span><b>AI team</b>
          <span>runs every turn</span><span className="tg tg-check"><Icon name="shield" size={12} />Evaluator referees</span><span className="tg tg-pm"><Icon name="user" size={12} />PM: light touch</span></>} />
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
    ["users", "Agent roster", "Idea, Builder, Evaluator and Reporter, each with a fixed role and fixed permissions.", false],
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
          { icon: "code", title: "Build", sub: "Builder agent", k: "studio" },
          { icon: "shield", title: "Test", sub: "Evaluator, independent", k: "gate" },
          { icon: "pen", title: "Report", sub: "Reporter agent", k: "studio" },
          { icon: "ledger", title: "Remember", sub: "Ledger, skills", k: "studio" },
        ]}
        arcs={["hypothesis, logged first", "code and backtest", "verdict with reasons", "write-up with sources", "what failed and why"]}
        hub={<><span className="fw-hub-ico"><Icon name="users" size={18} /></span><b>AI team</b><span>sets goal and budget, reviews what passed</span></>} />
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

// Top to bottom in the markup; read bottom-up: sources, then the three knowledge stores, then what they serve.
const LAYERS: Layer[] = [
  { icon: "search", name: "Services", owner: "for Studio agents and the PM", ownerCls: "tg-pm", status: "alerts built, too noisy",
    text: "What the engine does with the stores below.", chips: ["Search and Q&A with sources", "Premise monitor and alerts", "Briefs where every fact cites its filing"] },
  { icon: "clock", name: "Context graph", owner: "grows with every turn", ownerCls: "tg-led", status: "planned: decision records kept",
    text: "Why things were decided: each decision linked to the facts, thesis, people, rule and outcome behind it, searchable as precedent.",
    chips: ["Decision traces", "Thesis history", "Outcomes", "Alert ratings"] },
  { icon: "layers", name: "Knowledge layer", owner: "the AI team builds", ownerCls: "tg-sign", status: "facts built, theses planned",
    text: "What the team knows on top of the vendor graph, every item with its source.",
    chips: ["Sourced facts", "Definitions", "Theses and premises", "Skills"] },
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
        <li key={l.name} className={`ks-row ks-${i}`}>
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
