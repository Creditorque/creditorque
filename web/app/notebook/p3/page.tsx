/* eslint-disable @typescript-eslint/no-explicit-any */
import { site } from "@/lib/data";
import { Chip, num, pct } from "@/lib/format";
import { Findings } from "@/components/cards";
import { DecileChart, ImportanceBars } from "@/components/charts";

export const metadata = { title: "p3 Predictive signals" };

const ci = (c: number[], d = 3) => `[${c[0].toFixed(d)}, ${c[1].toFixed(d)}]`;
const NAMES: Record<string, string> = { ref: "Naive history (reference)", logit: "Logistic regression", gbm: "Gradient boosting" };

export default function P3() {
  const S = site(), p = S.p3;
  if (!p) return <p>No p3 report yet.</p>;
  const mod = S.modules.find((m) => m.id === "p3")!;
  const L = p.labels, A = p.audit, M = p.model, D = p.diagnostics;
  const g = M.skill.gbm, lg = M.skill.logit;
  const regimes = Object.keys(D.regimes);
  const lows: number[] = D.seed_lower.logit;
  return (
    <>
      <section>
        <span className="label">p3 · Predictive signals · {mod.status}</span>
        <h1>A structured model ranks issuers a little better than their own call history does</h1>
        <p className="lede">The question: will an issuer announce a redemption, call or tender of its debt
          within {L.horizon_days} days? Labels come from 8-K notices; features are balance-sheet
          ratios, maturities, rates and past events, each as known on the decision date. Two models are
          tested walk-forward on {M.folds} later blocks ({num(M.test_rows)} issuer-dates,{" "}
          {M.test_decisions} quarterly decisions) against a reference that knows only each issuer&apos;s size
          and whether it had an event in the past two years. The models, the p2 verdicts and the label and
          model expectations were pre-registered; the ranking-only, calibration, regime and importance
          checks are descriptive and were added after the first results.</p>
      </section>
      <section className="card plain">
        <span className="label">In plain words</span>
        <p style={{ margin: 0 }}>Companies often pay off bonds early (a call, redemption or tender), which changes what a
          bondholder earns. This model looks at each issuer every quarter and estimates the chance it
          announces one in the next six months. Among the tenth of issuers it ranks highest,{" "}
          {pct(M.decile_event_rate.gbm[9])} did so, against {pct(M.event_rate_test)} on average and{" "}
          {pct(M.decile_event_rate.gbm[0])} in the lowest tenth. That is better than a simple guess from each
          issuer&apos;s own past, and the gain passed the Evaluator. The edge is real but modest, and it
          comes mostly from past events; balance-sheet data adds a little. The details below are for
          readers who want the statistics.</p>
      </section>
      <section>
        <div className="tiles">
          <div className="tile"><div className="n">{pct(L.rate, 1)}</div><span className="small muted">event rate, {num(L.rows)} issuer-dates</span></div>
          <div className="tile"><div className="n">{g.bss.toFixed(3)}</div><span className="small muted">gradient boosting Brier skill, 95 % {ci(g.bss_ci)}</span></div>
          <div className="tile"><div className="n">{g.auc.toFixed(3)}</div><span className="small muted">gradient boosting AUC</span></div>
          <div className="tile"><div className="n">{A.gate.share.toFixed(3)}</div><span className="small muted">label precision at the LLM gate, {A.gate.k} of {A.gate.n} audited</span></div>
        </div>
      </section>
      <section>
        <h2>Skill over the naive history</h2>
        <p className="small muted" style={{ margin: 0 }}>Brier skill = 1 − Brier(model) / Brier(reference); above 0 means better probabilities. The interval resamples whole decision dates. &quot;Ranking only&quot; shifts the reference so its mean matches the model&apos;s in every block, which removes any gain from guessing a block&apos;s overall event rate.</p>
        <div className="tw"><table><tbody>
          <tr><th>Score</th><th className="num">Brier</th><th className="num">Brier skill</th><th className="num">95 % interval</th><th className="num">AUC</th><th className="num">Ranking only</th><th className="num">Blocks with higher AUC</th><th>p2 verdict</th></tr>
          <tr><td>{NAMES.ref}</td><td className="num">{M.brier.ref.toFixed(4)}</td><td className="num">—</td><td className="num">—</td><td className="num">{M.reference_vs_overall.auc.toFixed(3)}</td><td className="num">—</td><td className="num">—</td><td className="small muted">reference</td></tr>
          {["logit", "gbm"].map((m) => {
            const s = M.skill[m];
            return (
              <tr key={m}><td>{NAMES[m]}</td><td className="num">{M.brier[m].toFixed(4)}</td><td className="num">{s.bss.toFixed(4)}</td><td className="num">{ci(s.bss_ci, 4)}</td><td className="num">{s.auc.toFixed(3)}</td><td className="num">{D.matched[m].toFixed(4)}</td><td className="num">{D.folds_auc_above_reference[m]} of {D.folds}</td><td><Chip cls={s.verdict}>{s.verdict}</Chip></td></tr>
            );
          })}
        </tbody></table></div>
        <p className="prose" style={{ margin: 0 }}>Gradient boosting keeps {D.matched.gbm.toFixed(4)} of its {g.bss.toFixed(4)} when only ranking counts, so its gain is ranking issuers. The logistic regression keeps {D.matched.logit.toFixed(4)} of {lg.bss.toFixed(4)}: most of its gain is the per-block event rate. Under the first signal test its PASS was fragile: the bootstrap interval&apos;s lower end is {lows[0].toFixed(4)} with p2&apos;s bootstrap seed and {Math.min(...lows.slice(1)).toFixed(4)} to {Math.max(...lows.slice(1)).toFixed(4)} with {lows.length - 1} others. The current test rejects it, both over time blocks and across issuers (see the verdicts above). The reference&apos;s own estimation noise is worth about {D.reference_noise.toFixed(4)} of free skill to any model.</p>
      </section>
      <section>
        <h2>Event rate by score decile</h2>
        <div className="legend"><span><i style={{ background: "var(--muted)" }} />{NAMES.ref}</span><span><i style={{ background: "var(--s-gross)" }} />{NAMES.logit}</span><span><i style={{ background: "var(--s-net)" }} />{NAMES.gbm}</span></div>
        <DecileChart rates={M.decile_event_rate} />
        <p className="small muted" style={{ margin: 0 }}>Observed event rate in each tenth of the test rows, sorted by score (1 = lowest). The reference has few distinct values, so its deciles are flat until the issuers with past events. At half the events caught, precision is {pct(D.precision_at_50pct_recall.gbm, 1)} for gradient boosting and {pct(D.precision_at_50pct_recall.ref, 1)} for the reference.</p>
      </section>
      <section>
        <h2>Calibration and regimes</h2>
        <div className="tw"><table><tbody>
          <tr><th>Score</th><th className="num">Deciles off (of 10)</th><th className="num">Largest gap</th>{regimes.map((r) => <th key={r} className="num">Brier skill {r}</th>)}</tr>
          {["ref", "logit", "gbm"].map((m) => {
            const c = D.calibration[m];
            return (
              <tr key={m}><td>{NAMES[m]}</td><td className="num">{c.deciles_outside}</td><td className="num">{c.largest_gap.toFixed(3)}</td>
                {regimes.map((r) => <td key={r} className="num">{m === "ref" ? "—" : `${D.regimes[r][m][0].toFixed(3)} ${ci(D.regimes[r][m].slice(1))}`}</td>)}</tr>
            );
          })}
        </tbody></table></div>
        <p className="small muted" style={{ margin: 0 }}>Deciles off: deciles whose mean prediction lies outside the 95 % interval of the observed rate (date-block bootstrap). Regimes: {regimes.map((r) => `${r} (${D.regimes[r].decisions} decisions)`).join(", ")}. Gradient boosting&apos;s interval excludes zero in both; the logistic regression&apos;s only in the second.</p>
      </section>
      <section>
        <h2>What the models rely on</h2>
        <ImportanceBars groups={p.importance.gbm.groups} />
        <p className="small muted" style={{ margin: 0 }}>Rise in Brier score when one feature group is shuffled across a test block&apos;s rows, gradient boosting, pooled over blocks (hover for the blocks where it rose). Past events dominate; they also drive the reference, so shuffling them costs more than the model&apos;s whole gain over it ({p.importance.gbm.gain.toFixed(4)}).</p>
      </section>
      <section>
        <h2>Labels</h2>
        <p className="prose" style={{ margin: 0 }}>{num(L.events)} events among {num(L.rows)} issuer-dates ({L.issuers} issuers, {L.decisions} quarterly decisions). A rule finds the clear notices and one LLM call per filing decides the rest. {A.sample} filings were then labelled by two agents (agreement {pct(A.agreement, 1)}): the LLM gate held ({A.gate.k} of {A.gate.n}, 95 % {ci(A.gate.ci)}); the rule alone did not reach its pre-registered precision ({A.rule.k} of {A.rule.n}).</p>
        <ul className="prose" style={{ listStyle: "none", padding: 0, display: "grid", gap: 6, margin: 0 }}>
          {Object.entries(M.expectations as Record<string, any>).map(([k, v]) => {
            const good = k.endsWith("_suspect") ? !v : v;
            return <li key={k}><Chip cls={good ? "PASS" : "FAIL"}>{String(v)}</Chip> <code>{k}</code></li>;
          })}
        </ul>
        <p className="small muted" style={{ margin: 0 }}>Pre-registered model expectations as recorded; green marks the good outcome (for M3_leak_suspect, a warning flag, that is false).</p>
      </section>
      <section>
        <h2>What p3 taught</h2>
        <Findings list={S.findings.filter((f) => f.area === "p3")} outcomes={S.outcomes} />
        <p className="small muted">Sources: {p.sources.map((s: string) => <code key={s}>{s} </code>)} · reproduce: <code>{mod.reproduce}</code></p>
      </section>
    </>
  );
}
