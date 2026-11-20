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
  function overview() {
    const oc = S.finding_counts, vc = S.verdict_counts;
    const latest = S.findings.slice(-3).reverse();
    return `
    <section>
      <span class="label">Point-in-time credit research on public data</span>
      <h1>Every idea is judged by one referee, and the failures are kept.</h1>
      <p class="lede">The research modules share one data layer and one validation engine. Each
      result, good or bad, is logged, judged and published here with the reason. The
      <a href="#journey">journey</a> lists everything tried and what it taught.</p>
    </section>
    <section>
      <div class="tiles">
        ${Object.entries(S.outcomes).map(([k, v]) => `<div class="tile"><div class="n">${oc[k] || 0}</div>${chip(k, v)}</div>`).join("")}
        <div class="tile"><div class="n">${S.trials.length}</div><span class="chip c-plain">Trials judged</span></div>
        ${Object.entries(vc).map(([k, v]) => `<div class="tile"><div class="n">${v}</div>${chip(k, k)}</div>`).join("")}
      </div>
    </section>
    <section>
      <h2>Modules</h2>
      <div class="grid">${S.modules.map(moduleCard).join("")}</div>
    </section>
    <section>
      <h2>Latest findings</h2>
      <div class="timeline">${latest.map(findingCard).join("")}</div>
      <p><a href="#journey">All ${S.findings.length} findings →</a></p>
    </section>`;
  }

  function moduleCard(m) {
    const v = Object.entries(m.verdicts || {});
    const page = { p1: "#p1", p2: "#p2" }[m.id];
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
          <td class="num">${fmt(t.metrics.dsr)}</td><td class="num">${t.metrics.pbo === null ? esc(t.metrics.pbo_status) : fmt(t.metrics.pbo)}</td>
          <td class="num">${fmt(t.metrics.turnover_ann, 1)}</td><td class="num">${fmt(t.metrics.T, 0)}</td></tr>`).join("")}
      </table></div>
      <p class="small muted">Net SR: annualized Sharpe after costs (√12). DSR: Deflated Sharpe ratio within the trial's family. PBO: probability of backtest overfitting across the family.</p>
    </section>`;
  }

  function trialDetail(t) {
    return `<tr class="detail"><td colspan="8"><div style="display:grid;gap:10px">
      <div><span class="label">Hypothesis</span><div>${esc(t.hypothesis)}</div></div>
      <div><span class="label">Verdict reasons</span><ul style="margin:4px 0">${t.reasons.map((r) => `<li>${esc(r)}</li>`).join("")}</ul></div>
      <div><span class="label">Bias checks</span><div class="tw"><table>${t.bias_checks.map((c) => `<tr><td>${esc(c.name)}</td><td>${chip(c.status === "PASS" ? "PASS" : c.status, c.status)}</td><td class="small">${esc(c.reason)}</td></tr>`).join("")}</table></div></div>
      <div><span class="label">Net equity curve (growth of 1)</span>${sparkline(t.equity_curve)}</div>
      <div class="small muted">Commit <span class="mono">${esc(t.git_commit)}</span>${t.git_dirty ? " (dirty tree)" : ""} · reported ${esc(t.reported_at.slice(0, 16))} UTC · report <code>${esc(t.report)}</code> · DSR across the project ${fmt(t.metrics.dsr_project)} (${esc(t.metrics.n_trials_project)} trials)</div>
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
      <h1>The referee, tested on known answers</h1>
      <p class="lede">Before judging real research, the referee was run on synthetic strategies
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
  const VIEWS = { overview, journey, trials, p1, p2, journal, decisions };
  function render() {
    const name = (location.hash || "#overview").slice(1);
    const known = Object.hasOwn(VIEWS, name);
    const view = known ? VIEWS[name] : overview;
    $view.innerHTML = view();
    document.querySelectorAll("#nav a").forEach((a) => a.classList.toggle("on", a.getAttribute("href") === "#" + (known ? name : "overview")));
  }
  $view.addEventListener("click", (ev) => {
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
