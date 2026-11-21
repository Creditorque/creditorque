/* Renders window.SITE (written by `uv run python -m site_export.run`). Computes no statistics:
   every number shown is read from the exported report data. */
(function () {
  "use strict";
  const S = window.SITE;
  const $view = document.getElementById("view");
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const fmt = (v, d = 2) => (v === null || v === undefined || v === "" || Number.isNaN(v) ? "—" : typeof v === "number" ? v.toFixed(d) : esc(v));
  const signed = (v, d = 2) => (typeof v === "number" ? `<span class="${v < 0 ? "neg" : "pos"}">${v.toFixed(d)}</span>` : fmt(v, d));
  const chip = (cls, text) => `<span class="chip c-${esc(cls)}">${esc(text)}</span>`;
  const when = (ts) => (ts && /^\d{8}T\d{4}/.test(ts) ? `${ts.slice(0, 4)}-${ts.slice(4, 6)}-${ts.slice(6, 8)} ${ts.slice(9, 11)}:${ts.slice(11, 13)}` : esc(ts));
  const state = { outcome: "all", area: "all", tmodule: "all", tverdict: "all", tag: "all" };

  if (!S) {
    $view.innerHTML = '<p>Site data missing: run <code>make site</code>.</p>';
    return;
  }
  document.getElementById("foot").innerHTML =
    `Built ${esc(S.built_at)} on top of commit <span class="mono">${esc(S.git_commit)}</span>. ` +
    "Every number on this site is read from a committed report file; the site computes nothing.";

  /* ---------- views ---------- */
  /* ---------- capability story: numbers read from the exported reports ---------- */
  const pct = (v) => (typeof v === "number" ? `${Math.round(100 * v)} %` : "—");
  const num = (v) => (typeof v === "number" ? v.toLocaleString("en-US") : fmt(v));
  function evidence() {
    // p3: event rate in the highest and lowest score tenth of the gradient-boosting model
    const M3 = S.p3?.model, dec = M3?.decile_event_rate?.gbm || [];
    // p4: extraction size, checked precision over all fact kinds, peers that also alerted
    const X4 = S.p4?.extraction, P4 = S.p4?.precision?.table?.find((r) => r.kind === "all"), O4 = S.p4?.replay?.others;
    // p2: planted-flaw cases caught and clean cases passed, over all demo seeds
    const cases = S.p2_demo?.cases || [];
    const cheats = cases.filter((c) => c.expected === "REJECT"), clean = cases.filter((c) => c.expected === "PASS");
    // p1: every factor trial, its best gross and best net Sharpe ratio
    const T1 = S.p1?.table || [];
    const best = (k) => (T1.length ? Math.max(...T1.map((r) => r[k])) : null);
    return {
      top: pct(dec[9]), avg: pct(M3?.event_rate_test), bottom: pct(dec[0]),
      facts: num(X4?.items_kept), docs: num(X4?.documents), issuers: num(X4?.issuers), prec: pct(P4?.precision),
      peersAlert: num(O4?.issuers_with_alert?.any_relevant), peers: num(O4?.n),
      caught: cheats.filter((c) => c.verdict === "REJECT").length, cheats: cheats.length,
      passed: clean.filter((c) => c.verdict === "PASS").length, clean: clean.length,
      cleanInc: clean.filter((c) => c.verdict === "INCONCLUSIVE").length, cleanRej: clean.filter((c) => c.verdict === "REJECT").length,
      returned: num(X4?.items_returned), dropped: num(X4?.items_dropped_quote_not_found), flagged: num(X4?.items_value_not_in_quote),
      p3verdict: fmt(M3?.skill?.gbm?.verdict),
      trials: num(S.trials.length), rejected: num(S.verdict_counts.REJECT || 0),
      p1n: T1.length, p1rej: T1.filter((r) => r.verdict === "REJECT").length,
      gross: fmt(best("gross SR")), net: fmt(best("net SR")),
    };
  }

  // The four capabilities: one entry point, two engines, one outlet. Each carries its own
  // evaluation and risk assessment; every number is read from the exported reports.
  function capabilities() {
    const e = evidence();
    return [
      { id: "studio", n: 1, role: "Entry point", name: "Agent Studio", sub: "Autonomous research",
        tagline: "Summon a team of agents. Get back only what survives testing.",
        gets: "Ask a research question; agents plan, build, test and report, and a person approves.",
        evalTag: "planted flaws caught", riskTag: "false discoveries → every trial counted",
        proof: `${e.caught} of ${e.cheats} planted flaws caught`, status: ["mixed", "Evaluator built, orchestration planned"],
        problem: "Research output is capped by analyst hours, and simply generating more ideas only generates more false positives. Agents are useful only if every result they bring back has been tested and can be audited.",
        delivers: ["One place to summon agents for a task: test an idea, explain a spread move, brief an issuer.",
          "A roster of agents with fixed roles: Idea proposes, Builder writes the code, Evaluator judges, Reporter writes up with sources.",
          "Two modes: on request, or scheduled overnight with a morning list of what was tried and what passed.",
          "Agents call the Knowledge Engine and the Signal Forge as their tools."],
        how: ["State the task", "Agents propose and build", "Evaluator judges every result", "A person approves"],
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
        limit: "The Evaluator runs; the orchestration that lets a person summon a team of agents is not built yet.",
        next: ["A first research agent with a fixed budget of hypotheses, all judged by the Evaluator.", "A benchmark of research tasks to score agents before they are trusted."],
        links: [["#p2", "Technical page: the Evaluator demonstration"], ["#trials", "Every trial and its verdict"]] },
      { id: "knowledge", n: 2, role: "Engine", name: "Knowledge Engine", sub: "Knowledge layer",
        tagline: "Everything the market published and everything the PM knows, cited and put to work.",
        gets: "Issuer facts with their sources, the team's judgement as reusable skills, and alerts and briefs that act on both.",
        evalTag: "fact precision", riskTag: "invented facts → no source, no fact",
        proof: `${e.facts} facts, ${e.prec} correct`, status: ["mixed", "prototype, alerts too noisy"],
        problem: "No analyst can read every filing across a universe, and the team's best judgement lives in a few people's heads. Neither scales, and an AI answer that cannot be traced to its source is not usable in a credit committee.",
        delivers: ["Build: debt, maturities, covenants and management commitments as facts, each with the quote it came from, linked by issuer.",
          "Build: the PM's way of reading a filing, written down as a skill an agent can run, plus a memory of past decisions and why they were made.",
          "Act: when a filing lands, run the matching skill, compare with what was known, alert the holders and attach a sourced brief.",
          "Act: answer questions and draft committee briefs, every sentence with its source."],
        how: ["Read each filing", "Extract facts with a quote", "Drop any fact whose quote is not in the filing", "Run skills on new facts: alert, brief, answer"],
        evals: [["Fact precision against a hand-checked sample", `${e.prec}`],
          ["Facts dropped because their quote is not in the filing", `${e.dropped} of ${e.returned} returned`],
          ["Facts flagged because the number is not in the quote", `${e.flagged} flagged`],
          ["Alert precision: alerts that single out the issuer at risk", `weak: ${e.peersAlert} of ${e.peers} comparison issuers also alerted`],
          ["Skills agree with the PM's past decisions on historical cases", "next"]],
        risks: [["Invented facts", "A fact whose quote is not found in its filing is dropped", "built"],
          ["Misread numbers", "A number not found in its quote is flagged; a hand-checked sample measures precision", "built"],
          ["Alert fatigue: too many alerts, so real ones are ignored", "A minimum alert precision before alerts reach an analyst", "planned"],
          ["A skill drifts from how the PM actually judges", "Replay skills on past cases and have the PM correct them", "planned"],
          ["The team's know-how leaks", "Access control on skills and decision memory", "planned"]],
        evidence: [[e.facts, `facts from ${e.docs} filings of ${e.issuers} issuers`], [e.prec, "of facts correct in a hand-checked sample"],
          [num(S.decisions.length), "decision records kept with their reasons: a first form of decision memory"]],
        limit: `The alerts fire too often (${e.peersAlert} of ${e.peers} comparison issuers also alerted), so the engine is not yet ready to act on its own. PM know-how has not been distilled into skills yet.`,
        next: ["Rank alerts by severity and set a precision floor.", "Distil one PM workflow into a skill and replay it on past cases.", "Link issuer facts to macro themes such as rates and refinancing walls."],
        links: [["#p4", "Technical page: extraction, precision, replay"]] },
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
        links: [["#p3", "Technical page: skill, calibration, diagnostics"]] },
      { id: "credit", n: 4, role: "Outlet", name: "Systematic Credit", sub: "Portfolios and trading costs",
        tagline: "Turn signals that passed into portfolios, and pay for every trade.",
        gets: "Strategies tested the way they would really trade, costs included.",
        evalTag: "Sharpe after costs", riskTag: "trading costs → costs on by default",
        proof: `${e.p1rej} of ${e.p1n} strategies rejected`, status: ["mixed", "prototype, no edge after costs"],
        problem: "A factor that shines on paper often vanishes once trading costs and turnover are counted. Finding that out with real money is expensive.",
        delivers: ["Factor portfolios (value, quality, momentum, low risk) built from any signal that passed.", "Trading costs on by default; walk-forward tests only.", "Gross and net results side by side."],
        how: ["Score issuers each month", "Form portfolios", "Charge trading costs", "Evaluator verdict, then a person approves"],
        evals: [["Best Sharpe ratio before costs", e.gross], ["Best Sharpe ratio after costs", e.net],
          ["Strategies rejected by the Evaluator", `${e.p1rej} / ${e.p1n}`], ["Turnover, capacity and drawdown", "next"]],
        risks: [["Trading costs and illiquid bonds erase the edge", "Costs on by default; zero-cost runs must be labelled", "built"],
          ["Concentration in a few issuers", "Position and issuer limits", "planned"],
          ["A model drifts in live trading", "Pre-trade risk checks and a switch to turn a strategy off", "planned"]],
        evidence: [[e.gross, "best Sharpe ratio before costs"], [e.net, "best Sharpe ratio after costs: the small edge does not survive trading"]],
        limit: "The machinery works; the classic factors on public data did not beat their costs, so nothing ships. That honest no is the cost discipline working.",
        next: ["Feed Signal Forge and Knowledge Engine signals into the same portfolios.", "Better cost models from dealer quotes."],
        links: [["#p1", "Technical page: factor results and costs"]] },
    ];
  }

  function capLink(c, cls = "node") {
    return `<a class="${cls}" href="#cap-${c.id}"><span class="no">${c.n}</span><b>${esc(c.name)}</b><span>${esc(c.sub)} · ${esc(c.gets)}</span></a>`;
  }

  const RULES = `<div class="rules"><span class="label">Design rules</span><b>Every output sourced.</b><b>Every capability evaluated.</b><b>Every risk named with its control.</b><b>Every action approved by a person.</b></div>`;

  function overview() {
    const C = capabilities(), by = Object.fromEntries(C.map((c) => [c.id, c]));
    return `
    <section class="hero">
      <span class="label">Credit Research Lab</span>
      <h1>Agents do the reading and the testing. People make the calls.</h1>
      <p class="lede">Four capabilities for credit research. Agents read filings, forge signals and test
      ideas; by design, nothing reaches a portfolio until it passes evaluation and a person approves.
      What runs today are prototypes on public data that prove each piece; each page says what is
      built and what is planned.</p>
      ${RULES}
    </section>

    <section>
      <span class="label">How the capabilities fit</span>
      <h2>One entry point, two engines, one outlet</h2>
      <div class="map">
        <div class="pm"><b>Portfolio manager</b><span>asks questions, approves what ships</span></div>
        <div class="arrow">▼ tasks &nbsp;·&nbsp; ▲ results that passed, with sources</div>
        <div class="row2">
          ${capLink(by.studio, "wall")}
          <div class="arrow side">passed<br>signals →</div>
          ${capLink(by.credit)}
        </div>
        <div class="arrow">▲ agents call the engines as tools</div>
        <div class="row3">${capLink(by.knowledge)}${capLink(by.signals)}</div>
        <div class="arrow">▲</div>
        <div class="base"><b>Inputs, not capabilities</b><span>Vendor data (bought; public data stands in here) · filings and news · the PM's know-how</span></div>
      </div>
    </section>

    <section>
      <span class="label">Capabilities</span>
      <h2>What each one delivers, how we check it, what could go wrong</h2>
      <div class="caps">${C.map((c) => `
        <a class="caprow" href="#cap-${c.id}">
          <span class="no">${c.n}</span>
          <div class="cn"><b>${esc(c.name)}</b><span>${esc(c.role)} · ${esc(c.sub)}</span></div>
          <div class="cv"><span class="tag">${esc(c.tagline)}</span>
            <span class="er"><i>Evaluated by</i> ${esc(c.evalTag)} <i>Key risk</i> ${esc(c.riskTag)}</span></div>
          <div class="cp"><span class="proof">${esc(c.proof)}</span>${chip(c.status[0], c.status[1])}</div>
        </a>`).join("")}
      </div>
    </section>

    <section>
      <span class="label">Roadmap</span>
      <h2>From prototype to the PM's desk</h2>
      <div class="road">
        <div class="stage on"><span class="label">Stage 1 · now</span><b>Prototype</b><span>Both engines, the Evaluator and the portfolio machinery run end to end on public data. ${evidence().trials} ideas judged, failures published.</span></div>
        <div class="stage"><span class="label">Stage 2</span><b>Pilot</b><span>Vendor data and the team's coverage list. Holdings monitoring and issuer briefs from the Knowledge Engine; one PM workflow distilled into a skill; first agents in the Studio. Measure review time and alert precision.</span></div>
        <div class="stage"><span class="label">Stage 3</span><b>Production</b><span>The Studio as the team's daily entry point: agents on request and overnight, every result evaluated, every deployment approved.</span></div>
      </div>
      <p class="small muted">Want the details? The <a href="#notebook">Lab Notebook</a> holds every trial, result, decision and lesson.</p>
    </section>`;
  }

  function capPage(id) {
    const C = capabilities(), i = C.findIndex((c) => c.id === id), c = C[i];
    const prev = C[(i + C.length - 1) % C.length], next = C[(i + 1) % C.length];
    const rows = (r) => r.map(([a, b]) => `<tr><td>${esc(a)}</td><td>${esc(b)}</td></tr>`).join("");
    const riskRows = c.risks.map(([r, ctl, st]) => `<tr><td>${esc(r)}</td><td>${esc(ctl)}</td><td>${chip(st === "built" ? "worked" : "plain", st)}</td></tr>`).join("");
    return `
    <section class="hero">
      <a class="small" href="#overview">← All capabilities</a>
      <span class="label">${esc(c.role)} · ${esc(c.sub)}</span>
      <h1>${esc(c.name)}</h1>
      <p class="lede tagline">${esc(c.tagline)}</p>
      <div>${chip(c.status[0], c.status[1])}</div>
    </section>
    <section class="two">
      <div class="card"><span class="label">The problem</span><p>${esc(c.problem)}</p></div>
      <div class="card"><span class="label">What it does</span><ul>${c.delivers.map((d) => `<li>${esc(d)}</li>`).join("")}</ul></div>
    </section>
    <section>
      <span class="label">How it works</span>
      <ol class="flow">${c.how.map((h) => `<li>${esc(h)}</li>`).join("")}</ol>
    </section>
    <section class="two">
      <div class="card"><span class="label">How we evaluate it</span>
        <div class="tw"><table><thead><tr><th>Measure</th><th>Prototype</th></tr></thead><tbody>${rows(c.evals)}</tbody></table></div></div>
      <div class="card"><span class="label">Risks and controls</span>
        <div class="tw"><table><thead><tr><th>Risk</th><th>Control</th><th>Status</th></tr></thead><tbody>${riskRows}</tbody></table></div></div>
    </section>
    <section>
      <span class="label">Prototype evidence</span>
      <div class="ev">${c.evidence.map(([big, note]) => `<div class="card"><div class="big">${esc(big)}</div><p>${esc(note)}</p></div>`).join("")}</div>
      <p class="limit"><b>Honest limit.</b> ${esc(c.limit)}</p>
    </section>
    <section>
      <span class="label">Next</span>
      <ul class="nextl">${c.next.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
      ${c.links.length ? `<p class="small">${c.links.map(([h, t]) => `<a href="${h}">${esc(t)} →</a>`).join(" · ")}</p>` : ""}
    </section>
    <nav class="pager"><a href="#cap-${prev.id}">← ${prev.n} ${esc(prev.name)}</a><a href="#cap-${next.id}">${next.n} ${esc(next.name)} →</a></nav>`;
  }

  function notebook() {
    const oc = S.finding_counts, vc = S.verdict_counts;
    const pages = [["#journey", "Journey", "What worked and what did not, idea by idea."],
      ["#trials", "Trials", "Every idea judged by the Evaluator, with its verdict."],
      ["#p1", "Systematic Credit", "Factor strategies, gross and net of trading costs."],
      ["#p2", "Evaluator", "The Agent Studio's Evaluator catching planted flaws."],
      ["#p3", "Signal Forge", "Skill, calibration and diagnostics of the first signal family."],
      ["#p4", "Knowledge Engine", "Extraction counts, precision and a replay of the alerts."],
      ["#journal", "Journal", "How the build evolved, step by step."],
      ["#decisions", "Decisions", "Choices with real alternatives, and why."]];
    return `
    <section>
      <span class="label">Lab Notebook</span>
      <h1>The evidence behind the capabilities</h1>
      <p class="lede">Technical pages for readers who want the statistics, every trial and the full record of the build.</p>
      <div class="tiles">
        <div class="tile"><div class="n">${num(S.trials.length)}</div><div class="small muted">ideas judged (${num(vc.REJECT || 0)} rejected, ${num(vc.PASS || 0)} passed)</div></div>
        <div class="tile"><div class="n">${num(S.findings.length)}</div><div class="small muted">lessons recorded</div></div>
        <div class="tile"><div class="n">${num((oc.failed || 0) + (oc.mixed || 0))}</div><div class="small muted">failed or mixed, kept on record</div></div>
        <div class="tile"><div class="n">${num(oc.caught || 0)}</div><div class="small muted">mistakes caught by checks</div></div>
      </div>
    </section>
    <section><div class="grid">${pages.map(([h, t, d]) => `<a class="card nb" href="${h}"><b>${esc(t)} →</b><span class="small muted">${esc(d)}</span></a>`).join("")}</div></section>
    <section><h3>Modules and reproduce commands</h3><div class="grid">${S.modules.map(moduleCard).join("")}</div></section>
    <section><h3>Latest lessons</h3><div class="timeline">${S.findings.slice(-3).reverse().map(findingCard).join("")}</div></section>`;
  }

  function moduleCard(m) {
    const v = Object.entries(m.verdicts || {});
    const page = { p1: "#p1", p2: "#p2", p3: "#p3", p4: "#p4" }[m.id];
    return `<div class="card">
      <div class="label">${esc(m.id)} · ${esc(m.milestone)}</div>
      <h3>${page ? `<a href="${page}">${esc(m.name)}</a>` : esc(m.name)}</h3>
      <div>${chip(m.status === "planned" ? "plain" : "caught", m.status)}</div>
      <p class="small muted" style="margin:0">${esc(m.summary)}</p>
      ${v.length ? `<div class="filters">${v.map(([k, n]) => chip(k, `${n} ${k}`)).join(" ")}</div>` : ""}
      ${m.reproduce ? `<code class="small">${esc(m.reproduce)}</code>` : ""}
    </div>`;
  }

  function findingCard(f) {
    return `<article class="card finding o-${esc(f.outcome)}">
      <div class="meta">${chip(f.outcome, S.outcomes[f.outcome])}<span class="mono">${esc(f.id)}</span>
        <span>${when(f.date)}</span><span class="chip c-plain">${esc(f.area)}</span></div>
      <h3>${esc(f.title)}</h3>
      <div class="gist">${esc(f.gist)}</div>
      <details><summary class="small muted"><span class="caret">▸</span> What was tried and what happened</summary>
        <dl style="margin-top:8px"><dt>Tried</dt><dd>${esc(f.tried)}</dd><dt>Result</dt><dd>${esc(f.result)}</dd>
        <dt>Evidence</dt><dd>${f.evidence.map((e) => `<code>${esc(e)}</code>`).join(" ")}</dd></dl>
      </details>
    </article>`;
  }

  function journey() {
    const areas = ["all", ...new Set(S.findings.map((f) => f.area))];
    const list = S.findings.filter((f) => (state.outcome === "all" || f.outcome === state.outcome) && (state.area === "all" || f.area === state.area));
    const gist = (k) => S.findings.filter((f) => f.outcome === k).map((f) => `<li><span class="mono small">${esc(f.id)}</span> ${esc(f.gist)}</li>`).join("");
    return `
    <section>
      <span class="label">Journey</span>
      <h1>What we tried, what worked, what did not</h1>
      <p class="lede">Each finding is one idea with its outcome and the lesson. Failed and rejected
      ideas stay on the record; they are results too. Source: <code>docs/findings.toml</code>; full
      narrative in the <a href="#journal">journal</a>.</p>
    </section>
    <section class="gists">
      <div class="card"><div>${chip("worked", "What works")}</div><ul>${gist("worked")}</ul></div>
      <div class="card"><div>${chip("failed", "What does not")}</div><ul>${gist("failed")}</ul></div>
    </section>
    <section>
      <div class="filters" data-key="outcome">${["all", ...Object.keys(S.outcomes)].map((k) => btn(k, k === "all" ? "All outcomes" : S.outcomes[k], state.outcome)).join("")}</div>
      <div class="filters" data-key="area">${areas.map((a) => btn(a, a === "all" ? "All areas" : a, state.area)).join("")}</div>
      <p class="small muted" style="margin:0">${list.length} of ${S.findings.length} findings, in the order they were recorded.</p>
      <div class="timeline">${list.map(findingCard).join("")}</div>
    </section>`;
  }

  const btn = (val, text, cur) => `<button data-val="${esc(val)}" class="${val === cur ? "on" : ""}">${esc(text)}</button>`;

  function trials() {
    const mods = ["all", ...new Set(S.trials.map((t) => t.module))];
    const verd = ["all", ...new Set(S.trials.map((t) => t.verdict))];
    const list = S.trials.filter((t) => (state.tmodule === "all" || t.module === state.tmodule) && (state.tverdict === "all" || t.verdict === state.tverdict));
    return `
    <section>
      <span class="label">Experiment ledger</span>
      <h1>Every trial and its verdict</h1>
      <p class="lede">Each row is a trial registered in the ledger before it ran and judged by p2.
      Click a row for the reasons, bias checks and net equity curve.</p>
    </section>
    <section>
      <div class="filters" data-key="tmodule">${mods.map((m) => btn(m, m === "all" ? "All modules" : m, state.tmodule)).join("")}</div>
      <div class="filters" data-key="tverdict">${verd.map((v) => btn(v, v === "all" ? "All verdicts" : v, state.tverdict)).join("")}</div>
      <div class="tw"><table id="trials">
        <tr><th>Trial</th><th>Verdict</th><th class="num">Net SR</th><th class="num">Gross SR</th><th class="num">DSR</th><th class="num">PBO</th><th class="num">Turnover/yr</th><th class="num">Months</th></tr>
        ${list.map((t, i) => `<tr class="click" data-i="${S.trials.indexOf(t)}">
          <td class="mono small">${esc(t.trial_id)}</td><td>${chip(t.verdict, t.verdict)}</td>
          <td class="num">${signed(t.metrics.sharpe_ann_sqrt_q)}</td><td class="num">${signed(t.metrics.gross_sharpe_ann)}</td>
          <td class="num">${fmt(t.metrics.dsr)}</td><td class="num">${t.metrics.pbo === null && t.metrics.pbo_status ? esc(t.metrics.pbo_status) : fmt(t.metrics.pbo)}</td>
          <td class="num">${fmt(t.metrics.turnover_ann, 1)}</td><td class="num">${fmt(t.metrics.T, 0)}</td></tr>`).join("")}
      </table></div>
      <p class="small muted">Signal trials (p3) forecast probabilities and have no returns: their skill is in the row's detail. Net SR: annualized Sharpe after costs (√12). DSR: Deflated Sharpe ratio within the trial's family. PBO: probability of backtest overfitting across the family.</p>
    </section>`;
  }

  function trialDetail(t) {
    return `<tr class="detail"><td colspan="8"><div style="display:grid;gap:10px">
      <div><span class="label">Hypothesis</span><div>${esc(t.hypothesis)}</div></div>
      <div><span class="label">Verdict reasons</span><ul style="margin:4px 0">${t.reasons.map((r) => `<li>${esc(r)}</li>`).join("")}</ul></div>
      <div><span class="label">Bias checks</span><div class="tw"><table>${t.bias_checks.map((c) => `<tr><td>${esc(c.name)}</td><td>${chip(c.status === "PASS" ? "PASS" : c.status, c.status)}</td><td class="small">${esc(c.reason)}</td></tr>`).join("")}</table></div></div>
      ${t.equity_curve
        ? `<div><span class="label">Net equity curve (growth of 1)</span>${sparkline(t.equity_curve)}</div>`
        : `<div><span class="label">Signal skill (probability forecast, no returns)</span><div>Brier skill vs reference ${signed(t.metrics.bss, 3)} [${fmt(t.metrics.bss_ci?.[0], 3)}, ${fmt(t.metrics.bss_ci?.[1], 3)}] · AUC ${fmt(t.metrics.auc, 3)} · ${fmt(t.metrics.n, 0)} predictions</div></div>`}
      <div class="small muted">Commit <span class="mono">${esc(t.git_commit)}</span>${t.git_dirty ? " (dirty tree)" : ""} · reported ${esc(t.reported_at.slice(0, 16))} UTC · report <code>${esc(t.report)}</code> · ${t.metrics.n_trials_project != null ? `DSR across the project ${fmt(t.metrics.dsr_project)} (${esc(t.metrics.n_trials_project)} trials)` : `${fmt(t.metrics.n_trials, 0)} trials in the family`}</div>
    </div></td></tr>`;
  }

  function sparkline(ec) {
    const v = ec.values, n = v.length;
    if (!n) return "";
    const W = 640, H = 140, P = 28;
    const lo = Math.min(...v, 1), hi = Math.max(...v, 1);
    const x = (i) => P + (i / (n - 1)) * (W - 2 * P), y = (val) => H - P / 2 - ((val - lo) / (hi - lo || 1)) * (H - P);
    const d = v.map((val, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(val).toFixed(1)}`).join("");
    return `<div class="chart" style="max-width:640px"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Net equity curve">
      <line class="grid-line" x1="${P}" x2="${W - P}" y1="${y(1)}" y2="${y(1)}"/>
      <text class="axis-text" x="${W - P + 4}" y="${y(1) + 4}">1.0</text>
      <path d="${d}" fill="none" stroke="var(--s-net)" stroke-width="2"/>
      <text class="axis-text" x="${P}" y="${H - 2}">${esc(ec.dates[0].slice(0, 7))}</text>
      <text class="axis-text" x="${W - P}" y="${H - 2}" text-anchor="end">${esc(ec.dates[n - 1].slice(0, 7))} · ${v[n - 1].toFixed(2)}</text>
    </svg></div>`;
  }

  function p1() {
    const p = S.p1;
    if (!p) return "<p>No p1 report yet.</p>";
    const mod = S.modules.find((m) => m.id === "p1");
    const fs = S.findings.filter((f) => f.area === "p1");
    const bps = [...new Set(S.trials.filter((t) => t.module === "p1").map((t) => t.params.one_way_bps))].join(", ");
    return `
    <section>
      <span class="label">p1 · Systematic credit · ${esc(mod.status)}</span>
      <h1>A credit factor composite has a small gross edge that costs erase</h1>
      <p class="lede">Each month, issuers are scored on value, quality, momentum and low risk
      within their sector; the best fifth is held long and the worst fifth short, at ${esc(bps)} bps
      one way. Two return sources: real bond excess returns, and plan C (bond returns modelled from
      equity). All ${p.table.length} trials were registered before they ran.</p>
    </section>
    <section>
      <h2>Gross vs net Sharpe, every trial</h2>
      <div class="legend"><span><i style="background:var(--s-gross)"></i>Gross (before costs)</span><span><i style="background:var(--s-net)"></i>Net (after ${esc(bps)} bps one way)</span><span class="muted">The line between them is the cost.</span></div>
      ${dumbbell(p.table)}
    </section>
    <section>
      <h2>Mean return by quintile (% a year, equal weight)</h2>
      <p class="small muted" style="margin:0">Q5 is the best score. A working factor rises from Q1 to Q5.</p>
      ${quintTable(p.quintiles)}
    </section>
    <section>
      <h2>Plan C as a stand-in for bond returns</h2>
      <ul class="prose">${p.proxy.map((l) => `<li>${esc(l)}</li>`).join("")}</ul>
    </section>
    <section>
      <h2>What p1 taught</h2>
      <div class="timeline">${fs.map(findingCard).join("")}</div>
      <p class="small muted">Source: <code>${esc(p.source)}</code> · reproduce: <code>${esc(mod.reproduce)}</code> · <a href="#trials">trial table</a></p>
    </section>`;
  }

  function dumbbell(rows) {
    const W = 760, rowH = 20, L = 210, R = 24, T = 26;
    const vals = rows.flatMap((r) => [r["gross SR"], r["net SR"]]);
    const lo = Math.floor(Math.min(...vals, 0) * 2) / 2, hi = Math.ceil(Math.max(...vals, 0) * 2) / 2;
    const x = (v) => L + ((v - lo) / (hi - lo)) * (W - L - R);
    const H = T + rows.length * rowH + 10;
    const ticks = [];
    for (let t = lo; t <= hi + 1e-9; t += 0.5) ticks.push(t);
    const body = rows.map((r, i) => {
      const y = T + i * rowH + rowH / 2, g = r["gross SR"], n = r["net SR"];
      const tip = `${r.plan} ${r.trial}: gross ${g.toFixed(2)}, net ${n.toFixed(2)}, turnover ${r["turnover/yr"].toFixed(1)}/yr, ${r.verdict}`;
      return `<g><title>${esc(tip)}</title>
        <rect x="0" y="${y - rowH / 2}" width="${W}" height="${rowH}" fill="transparent"/>
        <text class="row-text" x="${L - 8}" y="${y + 4}" text-anchor="end">${esc(r.plan)} · ${esc(r.trial)}</text>
        <line x1="${x(g)}" x2="${x(n)}" y1="${y}" y2="${y}" stroke="var(--muted)" stroke-width="2"/>
        <circle cx="${x(g)}" cy="${y}" r="5" fill="var(--s-gross)" stroke="var(--surface)" stroke-width="2"/>
        <circle cx="${x(n)}" cy="${y}" r="5" fill="var(--s-net)" stroke="var(--surface)" stroke-width="2"/></g>`;
    }).join("");
    return `<div class="tw chart"><svg viewBox="0 0 ${W} ${H}" style="min-width:560px" role="img" aria-label="Gross and net Sharpe ratio per trial">
      ${ticks.map((t) => `<line class="grid-line" x1="${x(t)}" x2="${x(t)}" y1="${T - 6}" y2="${H - 6}" ${t === 0 ? 'stroke-width="2"' : ""}/><text class="axis-text" x="${x(t)}" y="${T - 10}" text-anchor="middle">${t.toFixed(1)}</text>`).join("")}
      ${body}</svg></div>
      <p class="small muted" style="margin:0">Annualized Sharpe ratio (√12). Hover a row for turnover and verdict.</p>`;
  }

  function quintTable(q) {
    const cols = ["Q1", "Q2", "Q3", "Q4", "Q5", "universe"];
    const all = q.flatMap((r) => cols.map((c) => r[c]));
    const max = Math.max(...all.map(Math.abs));
    const cell = (v) => `<td class="num"><div style="display:flex;align-items:center;gap:6px;justify-content:flex-end"><span>${v.toFixed(2)}</span><span style="display:inline-block;height:8px;width:${Math.round((Math.abs(v) / max) * 40)}px;background:var(--s-gross);border-radius:0 4px 4px 0;opacity:.7"></span></div></td>`;
    return `<div class="tw"><table><tr><th>Plan</th><th>Score</th>${cols.map((c) => `<th class="num">${c}</th>`).join("")}</tr>
      ${q.map((r) => `<tr><td>${esc(r.plan)}</td><td class="mono small">${esc(r.trial)}</td>${cols.map((c) => cell(r[c])).join("")}</tr>`).join("")}
    </table></div>`;
  }

  function p4() {
    const p = S.p4;
    if (!p) return "<p>No p4 report yet.</p>";
    const mod = S.modules.find((m) => m.id === "p4");
    const fs = S.findings.filter((f) => f.area === "p4");
    const x = p.extraction, r = p.replay, m = p.masked, c = p.confound;
    const n = (v) => (typeof v === "number" ? v.toLocaleString("en-US") : fmt(v));
    const exp = (e) => `<ul class="prose" style="list-style:none;padding:0;display:grid;gap:6px;margin:0">${Object.entries(e).map(([k, ok]) => `<li>${chip(ok ? "PASS" : "FAIL", ok ? "met" : "not met")} ${esc(k)}</li>`).join("")}</ul>`;
    const ai = (a) => a.premise_breach + a.falsifier + a.commitment_at_risk;
    const evRows = (tl) => tl.filter((t) => t.role === "event").map((t) => `<tr><td class="mono small">${esc(t.fired_at)}</td><td class="num">${t.days_before_event}</td><td>${esc(t.rule)}</td><td class="small">${esc(t.detail)}</td></tr>`).join("");
    const ev = p.event;
    return `
    <section>
      <span class="label">p4 · Knowledge layer · ${esc(mod.status)}</span>
      <h1>Facts with sources work; the alerts built on them do not single out the issuer in trouble</h1>
      <p class="lede">An LLM reads ${n(x.documents)} SEC filings of ${x.issuers} issuers from the
      ${x.window_months} months before one issuer's distress filing (CIK ${ev.cik}, 8-K filed
      ${esc(ev.filed)}) and returns facts, each with a verbatim quote that must be found in the
      filing. A written thesis is then checked at every filing date, using only what was known
      then. Every expectation below was committed before the run that tested it.</p>
    </section>
    <section>
      <h2>Extraction</h2>
      <div class="tiles">
        <div class="tile"><div class="n">${n(x.items_kept)}</div><span class="small muted">facts kept, of ${n(x.items_returned)} returned</span></div>
        <div class="tile"><div class="n">${n(x.items_dropped_quote_not_found)}</div><span class="small muted">dropped: quote not in the filing</span></div>
        <div class="tile"><div class="n">${n(x.calls)}</div><span class="small muted">LLM calls, ${x.calls_failed} failed</span></div>
        <div class="tile"><div class="n">$${x.cost_usd_list_price.toFixed(2)}</div><span class="small muted">at list price</span></div>
      </div>
      <h3>Precision of a random sample, by kind of fact</h3>
      <p class="small muted" style="margin:0">Labelled by ${esc(p.precision.labellers)}; agreement between them ${(100 * p.precision.agreement).toFixed(0)} %. "Unclear" labels are left out of the rate.</p>
      <div class="tw"><table><tr><th>Kind</th><th class="num">Labelled</th><th class="num">Correct</th><th class="num">Precision</th><th class="num">95 % interval (Wilson)</th><th class="num">Unclear</th></tr>
      ${p.precision.table.map((t) => `<tr${t.kind === "all" ? ' style="font-weight:600"' : ""}><td>${esc(t.kind)}</td><td class="num">${t.labelled}</td><td class="num">${t.correct}</td><td class="num">${t.precision.toFixed(2)}</td><td class="num">${t.wilson_lo.toFixed(2)} – ${t.wilson_hi.toFixed(2)}</td><td class="num">${t.unclear}</td></tr>`).join("")}
      </table></div>
    </section>
    <section>
      <h2>Replay of the ${esc(p.thesis.thesis)} thesis</h2>
      <p class="small muted" style="margin:0">Premises: ${Object.values(p.thesis.premises).map((t) => `<code>${esc(t)}</code>`).join(" and ")}. Falsifiers: ${p.thesis.falsifiers.map((f) => `<code>${esc(f)}</code>`).join(", ")}. Ledger trial <code>${esc(r.ledger_trial)}</code>.</p>
      ${exp(r.expectations)}
      <div class="legend"><span><i style="background:var(--s-net)"></i>Event issuer</span><span><i style="background:var(--s-gross)"></i>Control</span><span><i style="background:var(--muted)"></i>The other ${r.others.n} issuers</span></div>
      ${alertBars(c.issuers)}
      <p class="small muted" style="margin:0">${r.others.issuers_with_alert.any_relevant} of the other ${r.others.n} issuers also raised a relevant alert, so an alert alone does not point at the event issuer. Its first alert came ${r.event_issuer.first_relevant_days_before} days before the event.</p>
    </section>
    <section>
      <h2>Was the control's zero an extraction miss?</h2>
      <p class="prose" style="margin:0">The prompt was tuned on five pilot issuers, including the event issuer but not the control. Checked without new LLM calls: ${c.event_alerts_from_tuning_documents} of the event issuer's ${c.event_relevant_alerts} alerts came from the documents used for tuning, and a keyword scan finds no amendment sentence dated in the window in the control's filings. The scan does find likely misses at other issuers, which would add alerts there, not remove them.</p>
      <div class="tw"><table><tr><th>Group</th><th class="num">Issuers</th><th class="num">Median facts</th><th class="num">Median documents</th><th class="num">Facts per document</th></tr>
      ${c.yield.map((y) => `<tr><td>${esc(y.group)}</td><td class="num">${y.issuers}</td><td class="num">${y.facts}</td><td class="num">${y.docs}</td><td class="num">${y.facts_per_doc.toFixed(2)}</td></tr>`).join("")}</table></div>
    </section>
    <section>
      <h2>Masked replay: did the model just remember the story?</h2>
      <p class="prose" style="margin:0">The event and control filings were re-extracted with the issuer's names, tickers and subsidiary abbreviations hidden and every year shifted by ${m.extraction.year_shift}. A probe then asked the model to name each issuer from its masked text. Result: <strong>${esc(m.verdict)}</strong>. The alerts barely moved, but the model still knew both issuers, so the run cannot rule out memory.</p>
      ${exp(m.expectations)}
      <div class="tw"><table><tr><th>Issuer</th><th class="num">Relevant alerts, unmasked</th><th class="num">Masked</th><th class="num">First alert, days before</th><th>Probe named it</th><th>Probe guessed the real year</th></tr>
      ${m.masking.map((k) => { const u = m.unmasked[k.role + "_issuer"], v = m[k.role + "_issuer"]; return `<tr><td>${esc(k.role)} · <span class="mono">${k.cik}</span></td><td class="num">${ai(u)}</td><td class="num">${ai(v)}</td><td class="num">${v.first_relevant_days_before ?? "—"}</td><td>${chip(k.probe.named_issuer ? "FAIL" : "PASS", k.probe.named_issuer ? "yes, " + k.probe.confidence : "no")}</td><td>${chip(k.probe.real_year_guessed ? "FAIL" : "PASS", k.probe.real_year_guessed ? "yes" : "no")}</td></tr>`; }).join("")}
      </table></div>
      <details class="card"><summary><span class="caret">▸</span> <strong>The event issuer's alerts, unmasked and masked</strong></summary>
        <div class="tw"><table><tr><th>Fired at</th><th class="num">Days before</th><th>Rule</th><th>Detail</th></tr>
        <tr><td colspan="4" class="label">Unmasked</td></tr>${evRows(r.timeline)}
        <tr><td colspan="4" class="label">Masked</td></tr>${evRows(m.timeline)}</table></div></details>
      <p class="small muted" style="margin:0">${m.extraction.calls} extraction calls (${m.extraction.calls_failed} failed), $${m.extraction.cost_usd_list_price.toFixed(2)} at list price. Ledger trial <code>${esc(m.ledger_trial)}</code>.</p>
    </section>
    <section>
      <h2>What p4 taught</h2>
      <div class="timeline">${fs.map(findingCard).join("")}</div>
      <p class="small muted">Sources: ${p.sources.map((s) => `<code>${esc(s)}</code>`).join(" ")} · reproduce: <code>${esc(mod.reproduce)}</code></p>
    </section>`;
  }

  function alertBars(rows) {
    const color = { event: "var(--s-net)", control: "var(--s-gross)", other: "var(--muted)" };
    const sorted = rows.slice().sort((a, b) => b.falsifier_alerts - a.falsifier_alerts || a.cik - b.cik);
    const W = 760, rowH = 18, L = 170, R = 40, T = 24;
    const max = Math.max(1, ...rows.map((d) => d.falsifier_alerts));
    const x = (v) => L + (v / max) * (W - L - R);
    const H = T + sorted.length * rowH + 8;
    const ticks = [...Array(max + 1).keys()].filter((t) => max <= 10 || t % 2 === 0);
    const body = sorted.map((d, i) => {
      const y = T + i * rowH, v = d.falsifier_alerts, w = Math.max(0, x(v) - L);
      const tip = `CIK ${d.cik} (${d.role}${d.pilot ? ", pilot" : ""}): ${v} falsifier alert(s), ${d.covenant_amendment_facts} covenant amendment fact(s), ${d.amend_sentences_in_window} dated amendment sentence(s) in the window`;
      return `<g><title>${esc(tip)}</title><rect x="0" y="${y}" width="${W}" height="${rowH}" fill="transparent"/>
        <text class="row-text" x="${L - 8}" y="${y + rowH / 2 + 4}" text-anchor="end"${d.role !== "other" ? ' font-weight="700"' : ""}>${d.role !== "other" ? esc(d.role) + " · " : ""}${d.cik}</text>
        ${v ? `<path d="M${L} ${y + 3} h${w - 4} a4 4 0 0 1 4 4 v${rowH - 14} a4 4 0 0 1 -4 4 h${-(w - 4)} z" fill="${color[d.role]}"/>` : ""}
        <text class="axis-text" x="${x(v) + 6}" y="${y + rowH / 2 + 4}">${v}</text></g>`;
    }).join("");
    return `<div class="tw chart"><svg viewBox="0 0 ${W} ${H}" style="min-width:520px" role="img" aria-label="Falsifier alerts per issuer in the replay">
      ${ticks.map((t) => `<line class="grid-line" x1="${x(t)}" x2="${x(t)}" y1="${T - 4}" y2="${H - 6}"/><text class="axis-text" x="${x(t)}" y="${T - 8}" text-anchor="middle">${t}</text>`).join("")}
      ${body}</svg></div>
      <p class="small muted" style="margin:0">Falsifier alerts per issuer (covenant amendment or default dated within the staleness limit), unmasked replay. Hover a row for the extraction counts behind it.</p>`;
  }

  function p3() {
    const p = S.p3;
    if (!p) return "<p>No p3 report yet.</p>";
    const mod = S.modules.find((m) => m.id === "p3");
    const fs = S.findings.filter((f) => f.area === "p3");
    const L = p.labels, A = p.audit, M = p.model, D = p.diagnostics;
    const n = (v) => (typeof v === "number" ? v.toLocaleString("en-US") : fmt(v));
    const pct = (v, d = 1) => (typeof v === "number" ? `${(100 * v).toFixed(d)} %` : "—");
    const ci = (c, d = 3) => `[${c[0].toFixed(d)}, ${c[1].toFixed(d)}]`;
    const names = { ref: "Naive history (reference)", logit: "Logistic regression", gbm: "Gradient boosting" };
    const g = M.skill.gbm, lg = M.skill.logit;
    const regimes = Object.keys(D.regimes);
    const lows = D.seed_lower.logit;
    return `
    <section>
      <span class="label">p3 · Predictive signals · ${esc(mod.status)}</span>
      <h1>A structured model ranks issuers a little better than their own call history does</h1>
      <p class="lede">The question: will an issuer announce a redemption, call or tender of its debt
      within ${L.horizon_days} days? Labels come from 8-K notices; features are balance-sheet
      ratios, maturities, rates and past events, each as known on the decision date. Two models are
      tested walk-forward on ${M.folds} later blocks (${n(M.test_rows)} issuer-dates,
      ${M.test_decisions} quarterly decisions) against a reference that knows only each issuer's size
      and whether it had an event in the past two years. The models, the p2 verdicts and the label and
      model expectations were pre-registered; the ranking-only, calibration, regime and importance
      checks are descriptive and were added after the first results.</p>
    </section>
    <section class="card plain">
      <span class="label">In plain words</span>
      <p style="margin:0">Companies often pay off bonds early (a call, redemption or tender), which changes what a
      bondholder earns. This model looks at each issuer every quarter and estimates the chance it
      announces one in the next six months. Among the tenth of issuers it ranks highest,
      ${pct(M.decile_event_rate.gbm[9], 0)} did so, against ${pct(M.event_rate_test, 0)} on average and
      ${pct(M.decile_event_rate.gbm[0], 0)} in the lowest tenth. That is better than a simple guess from each
      issuer's own past, and the gain passed the project's referee. The edge is real but modest, and it
      comes mostly from past events; balance-sheet data adds a little. The details below are for
      readers who want the statistics.</p>
    </section>
    <section>
      <div class="tiles">
        <div class="tile"><div class="n">${pct(L.rate)}</div><span class="small muted">event rate, ${n(L.rows)} issuer-dates</span></div>
        <div class="tile"><div class="n">${g.bss.toFixed(3)}</div><span class="small muted">gradient boosting Brier skill, 95 % ${ci(g.bss_ci)}</span></div>
        <div class="tile"><div class="n">${g.auc.toFixed(3)}</div><span class="small muted">gradient boosting AUC</span></div>
        <div class="tile"><div class="n">${A.gate.share.toFixed(3)}</div><span class="small muted">label precision at the LLM gate, ${A.gate.k} of ${A.gate.n} audited</span></div>
      </div>
    </section>
    <section>
      <h2>Skill over the naive history</h2>
      <p class="small muted" style="margin:0">Brier skill = 1 − Brier(model) / Brier(reference); above 0 means better probabilities. The interval resamples whole decision dates. "Ranking only" shifts the reference so its mean matches the model's in every block, which removes any gain from guessing a block's overall event rate.</p>
      <div class="tw"><table><tr><th>Score</th><th class="num">Brier</th><th class="num">Brier skill</th><th class="num">95 % interval</th><th class="num">AUC</th><th class="num">Ranking only</th><th class="num">Blocks with higher AUC</th><th>p2 verdict</th></tr>
      <tr><td>${names.ref}</td><td class="num">${M.brier.ref.toFixed(4)}</td><td class="num">—</td><td class="num">—</td><td class="num">${M.reference_vs_overall.auc.toFixed(3)}</td><td class="num">—</td><td class="num">—</td><td class="small muted">reference</td></tr>
      ${["logit", "gbm"].map((m) => { const s = M.skill[m]; return `<tr><td>${names[m]}</td><td class="num">${M.brier[m].toFixed(4)}</td><td class="num">${s.bss.toFixed(4)}</td><td class="num">${ci(s.bss_ci, 4)}</td><td class="num">${s.auc.toFixed(3)}</td><td class="num">${D.matched[m].toFixed(4)}</td><td class="num">${D.folds_auc_above_reference[m]} of ${D.folds}</td><td>${chip(s.verdict, s.verdict)}</td></tr>`; }).join("")}
      </table></div>
      <p class="prose" style="margin:0">Gradient boosting keeps ${D.matched.gbm.toFixed(4)} of its ${g.bss.toFixed(4)} when only ranking counts, so its gain is ranking issuers. The logistic regression keeps ${D.matched.logit.toFixed(4)} of ${lg.bss.toFixed(4)}: most of its gain is the per-block event rate. Its PASS is fragile: the interval's lower end is ${lows[0].toFixed(4)} with p2's bootstrap seed and ${Math.min(...lows.slice(1)).toFixed(4)} to ${Math.max(...lows.slice(1)).toFixed(4)} with ${lows.length - 1} others. The reference's own estimation noise is worth about ${D.reference_noise.toFixed(4)} of free skill to any model.</p>
    </section>
    <section>
      <h2>Event rate by score decile</h2>
      <div class="legend"><span><i style="background:var(--muted)"></i>${names.ref}</span><span><i style="background:var(--s-gross)"></i>${names.logit}</span><span><i style="background:var(--s-net)"></i>${names.gbm}</span></div>
      ${decileChart(M.decile_event_rate)}
      <p class="small muted" style="margin:0">Observed event rate in each tenth of the test rows, sorted by score (1 = lowest). The reference has few distinct values, so its deciles are flat until the issuers with past events. At half the events caught, precision is ${pct(D.precision_at_50pct_recall.gbm)} for gradient boosting and ${pct(D.precision_at_50pct_recall.ref)} for the reference.</p>
    </section>
    <section>
      <h2>Calibration and regimes</h2>
      <div class="tw"><table><tr><th>Score</th><th class="num">Deciles off (of 10)</th><th class="num">Largest gap</th>${regimes.map((r) => `<th class="num">Brier skill ${esc(r)}</th>`).join("")}</tr>
      ${["ref", "logit", "gbm"].map((m) => { const c = D.calibration[m]; return `<tr><td>${names[m]}</td><td class="num">${c.deciles_outside}</td><td class="num">${c.largest_gap.toFixed(3)}</td>${regimes.map((r) => (m === "ref" ? '<td class="num">—</td>' : `<td class="num">${D.regimes[r][m][0].toFixed(3)} ${ci(D.regimes[r][m].slice(1))}</td>`)).join("")}</tr>`; }).join("")}
      </table></div>
      <p class="small muted" style="margin:0">Deciles off: deciles whose mean prediction lies outside the 95 % interval of the observed rate (date-block bootstrap). Regimes: ${regimes.map((r) => `${esc(r)} (${D.regimes[r].decisions} decisions)`).join(", ")}. Gradient boosting's interval excludes zero in both; the logistic regression's only in the second.</p>
    </section>
    <section>
      <h2>What the models rely on</h2>
      ${importanceBars(p.importance.gbm.groups)}
      <p class="small muted" style="margin:0">Rise in Brier score when one feature group is shuffled across a test block's rows, gradient boosting, pooled over blocks (hover for the blocks where it rose). Past events dominate; they also drive the reference, so shuffling them costs more than the model's whole gain over it (${p.importance.gbm.gain.toFixed(4)}).</p>
    </section>
    <section>
      <h2>Labels</h2>
      <p class="prose" style="margin:0">${n(L.events)} events among ${n(L.rows)} issuer-dates (${L.issuers} issuers, ${L.decisions} quarterly decisions). A rule finds the clear notices and one LLM call per filing decides the rest. ${A.sample} filings were then labelled by two agents (agreement ${pct(A.agreement)}): the LLM gate held (${A.gate.k} of ${A.gate.n}, 95 % ${ci(A.gate.ci)}); the rule alone did not reach its pre-registered precision (${A.rule.k} of ${A.rule.n}).</p>
      <ul class="prose" style="list-style:none;padding:0;display:grid;gap:6px;margin:0">${Object.entries(M.expectations).map(([k, v]) => { const good = k.endsWith("_suspect") ? !v : v; return `<li>${chip(good ? "PASS" : "FAIL", String(v))} <code>${esc(k)}</code></li>`; }).join("")}</ul>
      <p class="small muted" style="margin:0">Pre-registered model expectations as recorded; green marks the good outcome (for M3_leak_suspect, a warning flag, that is false).</p>
    </section>
    <section>
      <h2>What p3 taught</h2>
      <div class="timeline">${fs.map(findingCard).join("")}</div>
      <p class="small muted">Sources: ${p.sources.map((s) => `<code>${esc(s)}</code>`).join(" ")} · reproduce: <code>${esc(mod.reproduce)}</code></p>
    </section>`;
  }

  function decileChart(rates) {
    const W = 760, H = 280, L = 48, R = 20, T = 16, B = 36;
    const keys = ["ref", "logit", "gbm"], color = { ref: "var(--muted)", logit: "var(--s-gross)", gbm: "var(--s-net)" };
    const max = Math.ceil(Math.max(...keys.flatMap((k) => rates[k])) * 10) / 10;
    const x = (i) => L + (i + 0.5) * ((W - L - R) / 10), y = (v) => T + (1 - v / max) * (H - T - B);
    const yt = [...Array(Math.round(max * 20) + 1).keys()].map((i) => i * 0.05);
    const grid = yt.map((t) => `<line class="grid-line" x1="${L}" x2="${W - R}" y1="${y(t)}" y2="${y(t)}"/><text class="axis-text" x="${L - 6}" y="${y(t) + 4}" text-anchor="end">${Math.round(t * 100)} %</text>`).join("");
    const xt = [...Array(10).keys()].map((i) => `<text class="axis-text" x="${x(i)}" y="${H - B + 18}" text-anchor="middle">${i + 1}</text>`).join("");
    const lines = keys.map((k) => `<polyline fill="none" stroke="${color[k]}" stroke-width="2" points="${rates[k].map((v, i) => `${x(i)},${y(v)}`).join(" ")}"/>`).join("");
    const dots = keys.map((k) => rates[k].map((v, i) => `<g><title>${esc(k)} · decile ${i + 1}: ${(100 * v).toFixed(1)} % events</title><circle cx="${x(i)}" cy="${y(v)}" r="10" fill="transparent"/><circle cx="${x(i)}" cy="${y(v)}" r="4" fill="${color[k]}" stroke="var(--surface)" stroke-width="2"/></g>`).join("")).join("");
    return `<div class="tw chart"><svg viewBox="0 0 ${W} ${H}" style="min-width:520px" role="img" aria-label="Observed event rate by score decile for the reference and both models">
      ${grid}${xt}<text class="axis-text" x="${(L + W - R) / 2}" y="${H - 4}" text-anchor="middle">score decile (1 = lowest predicted)</text>${lines}${dots}</svg></div>`;
  }

  function importanceBars(groups) {
    const W = 760, rowH = 22, L = 130, R = 70, T = 8;
    const max = Math.max(...groups.map((d) => d.d_brier));
    const x = (v) => L + (Math.max(0, v) / max) * (W - L - R);
    const H = T + groups.length * rowH + 4;
    const body = groups.map((d, i) => {
      const yy = T + i * rowH, w = x(d.d_brier) - L;
      return `<g><title>${esc(d.unit)}: Brier rises ${d.d_brier.toFixed(6)}; rose in ${d.folds_positive} of ${d.folds} blocks</title><rect x="0" y="${yy}" width="${W}" height="${rowH}" fill="transparent"/>
        <text class="row-text" x="${L - 8}" y="${yy + rowH / 2 + 4}" text-anchor="end">${esc(d.unit.replace("_", " "))}</text>
        ${w > 4 ? `<path d="M${L} ${yy + 4} h${w - 4} a4 4 0 0 1 4 4 v${rowH - 16} a4 4 0 0 1 -4 4 h${-(w - 4)} z" fill="var(--s-net)"/>` : ""}
        <text class="axis-text" x="${x(d.d_brier) + 6}" y="${yy + rowH / 2 + 4}">${d.d_brier.toFixed(4)}</text></g>`;
    }).join("");
    return `<div class="tw chart"><svg viewBox="0 0 ${W} ${H}" style="min-width:520px" role="img" aria-label="Permutation importance by feature group">${body}</svg></div>`;
  }

  function p2() {
    const d = S.p2_demo;
    if (!d) return "<p>No p2 demo report yet.</p>";
    const mod = S.modules.find((m) => m.id === "p2");
    const byCase = {};
    d.cases.forEach((c) => (byCase[c.case] ||= { name: c.name, expected: c.expected, seeds: [] }).seeds.push(c));
    const fs = S.findings.filter((f) => f.area === "p2");
    const cal = d.calibration.cells;
    return `
    <section>
      <span class="label">p2 · Research validation engine · ${esc(mod.status)}</span>
      <h1>The Evaluator, tested on known answers</h1>
      <p class="lede">Before judging real research, the Evaluator was run on synthetic strategies
      whose truth is known: classic backtest cheats, a clean strategy, and pure noise to measure how
      often it is fooled. ${d.seeds} seeds per case.</p>
    </section>
    <section>
      <h2>Demo cases</h2>
      <div class="tw"><table><tr><th>Case</th><th>Expected</th>${byCase[1].seeds.map((s) => `<th>Seed ${s.seed}</th>`).join("")}<th>Example</th></tr>
      ${Object.entries(byCase).map(([k, c]) => `<tr><td>${k}. ${esc(c.name)}</td><td>${chip(c.expected, c.expected)}</td>${c.seeds.map((s) => `<td title="${esc(s.reasons.join("; "))}">${chip(s.verdict, s.verdict)}</td>`).join("")}<td class="small">${esc(c.seeds[0].headline)}</td></tr>`).join("")}
      </table></div>
    </section>
    <section>
      <h2>Calibration: how often does it PASS?</h2>
      <p class="small muted" style="margin:0">Share of ${d.calibration.n_per_cell} simulated strategies that PASS, by true Sharpe. At true Sharpe 0 this is the false positive rate.</p>
      ${calTable(cal)}
    </section>
    <section>
      <h2>What building the referee taught</h2>
      <div class="timeline">${fs.map(findingCard).join("")}</div>
      <p class="small muted">Source: <code>reports/p2_demo/summary.json</code> · reproduce: <code>${esc(mod.reproduce)}</code></p>
    </section>`;
  }

  function calTable(cells) {
    const sh = [...new Set(cells.map((c) => c.true_sharpe_ann))].sort((a, b) => a - b);
    const rows = {};
    cells.forEach((c) => ((rows[`${c.generator} · ${c.years} y`] ||= {})[c.true_sharpe_ann] = c.pass_rate));
    return `<div class="tw"><table><tr><th>Returns · length</th>${sh.map((s) => `<th class="num">SR ${s.toFixed(1)}</th>`).join("")}</tr>
      ${Object.entries(rows).map(([k, r]) => `<tr><td>${esc(k)}</td>${sh.map((s) => `<td class="num">${r[s] === undefined ? "—" : (100 * r[s]).toFixed(1) + " %"}</td>`).join("")}</tr>`).join("")}
    </table></div>`;
  }

  function journal() {
    const tags = ["all", ...new Set(S.journal.flatMap((e) => e.tags))];
    const list = S.journal.filter((e) => state.tag === "all" || e.tags.includes(state.tag)).slice().reverse();
    return `
    <section>
      <span class="label">Engineering journal</span>
      <h1>How the build evolved, step by step</h1>
      <p class="lede">Written as the work happened; entries are never edited, only corrected by later
      ones. Most recently recorded first. Source: <code>docs/journal.md</code>.</p>
      <div class="filters" data-key="tag">${tags.map((t) => btn(t, t === "all" ? "All tags" : t, state.tag)).join("")}</div>
    </section>
    <section class="timeline">${list.map((e) => `<details class="card"><summary><span class="caret">▸</span>
      <span class="small muted mono">${when(e.date)}</span> <strong>${esc(e.title)}</strong>
      <span>${e.tags.map((t) => ` <span class="chip c-${t === "failure" ? "failed" : "plain"}">${esc(t)}</span>`).join("")}</span></summary>
      <div class="prose">${e.html}</div></details>`).join("")}</section>`;
  }

  function decisions() {
    return `
    <section>
      <span class="label">Decision records</span>
      <h1>Decisions with real alternatives</h1>
      <p class="lede">Accepted records are never rewritten; a change of mind is a new record.
      Source: <code>docs/decisions/</code>.</p>
    </section>
    <section class="timeline">${S.decisions.map((d) => `<details class="card"><summary><span class="caret">▸</span>
      <span class="mono small muted">ADR-${esc(d.id)}</span> <strong>${esc(d.title)}</strong>
      ${chip(d.status.startsWith("accepted") ? "worked" : "plain", d.status)}</summary>
      <div class="prose">${d.html}</div></details>`).join("")}</section>`;
  }

  /* ---------- router ---------- */
  const CAPS = ["studio", "knowledge", "signals", "credit"];
  // Earlier capability routes keep working.
  const ALIAS = { "cap-data": "overview", "cap-radar": "cap-signals", "cap-forge": "cap-credit", "cap-firewall": "cap-studio", "cap-autopilot": "cap-studio" };
  const VIEWS = { overview, notebook, journey, trials, p1, p2, p3, p4, journal, decisions };
  CAPS.forEach((id) => { VIEWS["cap-" + id] = () => capPage(id); });
  const NOTEBOOK = new Set(["notebook", "journey", "trials", "p1", "p2", "p3", "p4", "journal", "decisions"]);
  function render() {
    const raw = (location.hash || "#overview").slice(1), name = ALIAS[raw] || raw;
    const key = Object.hasOwn(VIEWS, name) ? name : "overview";
    const back = key !== "notebook" && NOTEBOOK.has(key) ? '<a class="small" href="#notebook">← Lab Notebook</a>' : "";
    $view.innerHTML = back + VIEWS[key]();
    const tab = NOTEBOOK.has(key) ? "#notebook" : "#overview";
    document.querySelectorAll("#nav a").forEach((a) => a.classList.toggle("on", a.getAttribute("href") === tab));
  }
  $view.addEventListener("click", (ev) => {
    const j = ev.target.closest("[data-jump]");
    if (j) {
      ev.preventDefault();
      document.getElementById(j.dataset.jump)?.scrollIntoView({ behavior: "smooth", block: "start" });
      return;
    }
    const b = ev.target.closest(".filters button");
    if (b) {
      state[b.parentElement.dataset.key] = b.dataset.val;
      const y = window.scrollY;
      render();
      window.scrollTo(0, y);
      return;
    }
    const row = ev.target.closest("tr.click");
    if (row) {
      const next = row.nextElementSibling;
      if (next && next.classList.contains("detail")) next.remove();
      else row.insertAdjacentHTML("afterend", trialDetail(S.trials[+row.dataset.i]));
    }
  });
  window.addEventListener("hashchange", () => { render(); window.scrollTo(0, 0); });
  render();
})();
