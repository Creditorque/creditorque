/* eslint-disable @typescript-eslint/no-explicit-any */
import { site } from "@/lib/data";
import { Chip, num } from "@/lib/format";
import { Expectations, Findings } from "@/components/cards";
import { AlertBars } from "@/components/charts";

export const metadata = { title: "p4 Context Engine on real filings" };

const relevant = (a: any) => a.premise_breach + a.falsifier + a.commitment_at_risk;

function EventRows({ tl }: { tl: any[] }) {
  return <>{tl.filter((t) => t.role === "event").map((t, i) => (
    <tr key={i}><td className="mono small">{t.fired_at}</td><td className="num">{t.days_before_event}</td><td>{t.rule}</td><td className="small">{t.detail}</td></tr>
  ))}</>;
}

export default function P4() {
  const S = site(), p = S.p4;
  if (!p) return <p>No p4 report yet.</p>;
  const mod = S.modules.find((m) => m.id === "p4")!;
  const x = p.extraction, r = p.replay, m = p.masked, c = p.confound, ev = p.event;
  return (
    <>
      <section>
        <span className="label">p4 · Context Engine on real filings · {mod.status}</span>
        <h1>Facts with sources work; the alerts built on them do not single out the issuer in trouble</h1>
        <p className="lede">An LLM reads {num(x.documents)} SEC filings of {x.issuers} issuers from the{" "}
          {x.window_months} months before one issuer&apos;s distress filing (CIK {ev.cik}, 8-K filed{" "}
          {ev.filed}) and returns facts, each with a verbatim quote that must be found in the
          filing. A written thesis is then checked at every filing date, using only what was known
          then. Every expectation below was committed before the run that tested it.</p>
      </section>
      <section>
        <h2>Extraction</h2>
        <div className="tiles">
          <div className="tile"><div className="n">{num(x.items_kept)}</div><span className="small muted">facts kept, of {num(x.items_returned)} returned</span></div>
          <div className="tile"><div className="n">{num(x.items_dropped_quote_not_found)}</div><span className="small muted">dropped: quote not in the filing</span></div>
          <div className="tile"><div className="n">{num(x.calls)}</div><span className="small muted">LLM calls, {x.calls_failed} failed</span></div>
          <div className="tile"><div className="n">${x.cost_usd_list_price.toFixed(2)}</div><span className="small muted">at list price</span></div>
        </div>
        <h3>Precision of a random sample, by kind of fact</h3>
        <p className="small muted" style={{ margin: 0 }}>Labelled by {p.precision.labellers}; agreement between them {(100 * p.precision.agreement).toFixed(0)} %. &quot;Unclear&quot; labels are left out of the rate.</p>
        <div className="tw"><table><tbody>
          <tr><th>Kind</th><th className="num">Labelled</th><th className="num">Correct</th><th className="num">Precision</th><th className="num">95 % interval (Wilson)</th><th className="num">Unclear</th></tr>
          {p.precision.table.map((t: any) => (
            <tr key={t.kind} style={t.kind === "all" ? { fontWeight: 600 } : undefined}><td>{t.kind}</td><td className="num">{t.labelled}</td><td className="num">{t.correct}</td><td className="num">{t.precision.toFixed(2)}</td><td className="num">{t.wilson_lo.toFixed(2)} – {t.wilson_hi.toFixed(2)}</td><td className="num">{t.unclear}</td></tr>
          ))}
        </tbody></table></div>
      </section>
      <section>
        <h2>Replay of the {p.thesis.thesis} thesis</h2>
        <p className="small muted" style={{ margin: 0 }}>Premises: {Object.values(p.thesis.premises as Record<string, string>).map((t, i) => <span key={t}>{i > 0 && " and "}<code>{t}</code></span>)}. Falsifiers: {(p.thesis.falsifiers as string[]).map((f, i) => <span key={f}>{i > 0 && ", "}<code>{f}</code></span>)}. Ledger trial <code>{r.ledger_trial}</code>.</p>
        <Expectations e={r.expectations} />
        <div className="legend"><span><i style={{ background: "var(--s-net)" }} />Event issuer</span><span><i style={{ background: "var(--s-gross)" }} />Control</span><span><i style={{ background: "var(--muted)" }} />The other {r.others.n} issuers</span></div>
        <AlertBars rows={c.issuers} />
        <p className="small muted" style={{ margin: 0 }}>{r.others.issuers_with_alert.any_relevant} of the other {r.others.n} issuers also raised a relevant alert, so an alert alone does not point at the event issuer. Its first alert came {r.event_issuer.first_relevant_days_before} days before the event.</p>
      </section>
      <section>
        <h2>Was the control&apos;s zero an extraction miss?</h2>
        <p className="prose" style={{ margin: 0 }}>The prompt was tuned on five pilot issuers, including the event issuer but not the control. Checked without new LLM calls: {c.event_alerts_from_tuning_documents} of the event issuer&apos;s {c.event_relevant_alerts} alerts came from the documents used for tuning, and a keyword scan finds no amendment sentence dated in the window in the control&apos;s filings. The scan does find likely misses at other issuers, which would add alerts there, not remove them.</p>
        <div className="tw"><table><tbody>
          <tr><th>Group</th><th className="num">Issuers</th><th className="num">Median facts</th><th className="num">Median documents</th><th className="num">Facts per document</th></tr>
          {c.yield.map((y: any) => <tr key={y.group}><td>{y.group}</td><td className="num">{y.issuers}</td><td className="num">{y.facts}</td><td className="num">{y.docs}</td><td className="num">{y.facts_per_doc.toFixed(2)}</td></tr>)}
        </tbody></table></div>
      </section>
      <section>
        <h2>Masked replay: did the model just remember the story?</h2>
        <p className="prose" style={{ margin: 0 }}>The event and control filings were re-extracted with the issuer&apos;s names, tickers and subsidiary abbreviations hidden and every year shifted by {m.extraction.year_shift}. A probe then asked the model to name each issuer from its masked text. Result: <strong>{m.verdict}</strong>. The alerts barely moved, but the model still knew both issuers, so the run cannot rule out memory.</p>
        <Expectations e={m.expectations} />
        <div className="tw"><table><tbody>
          <tr><th>Issuer</th><th className="num">Relevant alerts, unmasked</th><th className="num">Masked</th><th className="num">First alert, days before</th><th>Probe named it</th><th>Probe guessed the real year</th></tr>
          {m.masking.map((k: any) => {
            const u = m.unmasked[k.role + "_issuer"], v = m[k.role + "_issuer"];
            return (
              <tr key={k.role}><td>{k.role} · <span className="mono">{k.cik}</span></td><td className="num">{relevant(u)}</td><td className="num">{relevant(v)}</td><td className="num">{v.first_relevant_days_before ?? "—"}</td>
                <td><Chip cls={k.probe.named_issuer ? "FAIL" : "PASS"}>{k.probe.named_issuer ? `yes, ${k.probe.confidence}` : "no"}</Chip></td>
                <td><Chip cls={k.probe.real_year_guessed ? "FAIL" : "PASS"}>{k.probe.real_year_guessed ? "yes" : "no"}</Chip></td></tr>
            );
          })}
        </tbody></table></div>
        <details className="card"><summary><span className="caret">▸</span> <strong>The event issuer&apos;s alerts, unmasked and masked</strong></summary>
          <div className="tw"><table><tbody>
            <tr><th>Fired at</th><th className="num">Days before</th><th>Rule</th><th>Detail</th></tr>
            <tr><td colSpan={4} className="label">Unmasked</td></tr><EventRows tl={r.timeline} />
            <tr><td colSpan={4} className="label">Masked</td></tr><EventRows tl={m.timeline} />
          </tbody></table></div></details>
        <p className="small muted" style={{ margin: 0 }}>{m.extraction.calls} extraction calls ({m.extraction.calls_failed} failed), ${m.extraction.cost_usd_list_price.toFixed(2)} at list price. Ledger trial <code>{m.ledger_trial}</code>.</p>
      </section>
      <section>
        <h2>What p4 taught</h2>
        <Findings list={S.findings.filter((f) => f.area === "p4")} outcomes={S.outcomes} />
        <p className="small muted">Sources: {p.sources.map((s: string) => <code key={s}>{s} </code>)} · reproduce: <code>{mod.reproduce}</code></p>
      </section>
    </>
  );
}
