/* eslint-disable @typescript-eslint/no-explicit-any */
import { site } from "@/lib/data";
import { Chip, num } from "@/lib/format";
import { Findings } from "@/components/cards";

export const metadata = { title: "p5 Research agent" };

const STAGES: [string, string][] = [
  ["proposed", "Proposed"],
  ["evaluated", "Backtested and judged"],
  ["passed_discovery", "Passed discovery"],
  ["holdout_not_contradicted", "Not contradicted on the holdout"],
];
const f2 = (v: number | null | undefined) => (v == null ? "—" : v.toFixed(2));

export default function P5() {
  const S = site(), p = S.p5;
  if (!p) return <p>No p5 run yet.</p>;
  const mod = S.modules.find((m) => m.id === "p5")!;
  const F = p.funnel;
  const rows = [...p.rows].sort((a: any, b: any) => b.sharpe_sqrt12 - a.sharpe_sqrt12);
  const grossUp = rows.filter((r: any) => r.gross_sharpe_ann > 0).length;
  const netUp = rows.filter((r: any) => r.sharpe_sqrt12 > 0).length;
  return (
    <>
      <section>
        <span className="label">p5 · Research agent · {mod.status}</span>
        <h1>An LLM proposed thirty credit factors; every one was counted, and none survived</h1>
        <p className="lede">One model call proposed {F.proposed} hypotheses, each a one-line expression over
          point-in-time bond and balance-sheet fields. All {F.proposed} were registered with the Evaluator
          before any was parsed, so the bar each had to clear counts all of them. Code, not the model,
          backtested each as a long-short portfolio on real bond excess returns after trading costs
          ({F.discovery[0]} to {F.discovery[1]}), and a separate model call commented on the results
          without seeing why the ideas were proposed. The expectations were committed before the run.</p>
      </section>
      <section className="card plain">
        <span className="label">In plain words</span>
        <p style={{ margin: 0 }}>Letting an AI search for strategies is the fastest way to fool yourself: try enough
          ideas and one looks good by luck. Here every idea counts, the AI never grades its own work, and
          the most recent three years were kept back for a single final check. {grossUp} of {F.proposed} ideas
          made money before trading costs; {netUp} did after them, and not by enough to rule out luck. An
          honest &quot;none of thirty&quot; is what this kind of loop should be able to say.</p>
      </section>
      <section>
        <h2>Funnel</h2>
        <div className="tw"><table><tbody>
          <tr><th>Stage</th><th className="num">Hypotheses</th><th style={{ width: "50%" }}></th></tr>
          {STAGES.map(([k, label]) => (
            <tr key={k}><td>{label}</td><td className="num">{F[k]}</td>
              <td><div style={{ height: 10, borderRadius: 4, background: "var(--s-net)", width: `${(100 * F[k]) / F.proposed}%`, minWidth: F[k] ? 4 : 0 }} /></td></tr>
          ))}
        </tbody></table></div>
        <p className="small muted" style={{ margin: 0 }}>Not parsed: {F.not_parsed}; crashed: {F.crashed}. The ledger agrees: {F.ledger.registered} registered,{" "}
          {F.ledger.completed} completed, {F.ledger.failed} failed. Every verdict is REJECT with survivorship among its reasons, as
          pre-registered: on this panel that check measures data coverage (issuers that later leave are
          missing more months), not a selection bias in the ideas. The holdout ({F.holdout[0]} to {F.holdout[1]}) was never reached.</p>
      </section>
      <section>
        <h2>Every hypothesis</h2>
        <div className="tw"><table><tbody>
          <tr><th>Hypothesis</th><th>Expression</th><th className="num">Gross Sharpe</th><th className="num">Net Sharpe</th><th className="num">95 % interval</th><th className="num">DSR</th><th>Verdict</th><th>Critic</th></tr>
          {rows.map((r: any) => (
            <tr key={r.id}>
              <td><strong>{r.name}</strong><div className="small muted">{r.rationale}</div></td>
              <td className="mono small">{r.expected_sign === "-" ? "−(" : ""}{r.expression}{r.expected_sign === "-" ? ")" : ""}</td>
              <td className="num">{f2(r.gross_sharpe_ann)}</td>
              <td className="num">{f2(r.sharpe_sqrt12)}</td>
              <td className="num">{r.ci95 ? `[${f2(r.ci95[0])}, ${f2(r.ci95[1])}]` : "—"}</td>
              <td className="num">{f2(r.dsr)}</td>
              <td>{r.verdict ? <Chip cls={r.verdict}>{r.verdict}</Chip> : <span className="small">{r.stop_reason}</span>}</td>
              <td className="small">{r.critic_note}</td>
            </tr>
          ))}
        </tbody></table></div>
        <p className="small muted" style={{ margin: 0 }}>Sharpe ratios are annualized; the interval assumes independent monthly returns. DSR is the
          Deflated Sharpe ratio with all {F.proposed} hypotheses counted; 0.95 would be needed to pass. A hypothesis
          whose score is tied for many issuers (for example a share that is often exactly 0) can trade heavily as the
          tie moves between quintiles; the worst row is that case.</p>
      </section>
      <section>
        <h2>What p5 taught</h2>
        <Findings list={S.findings.filter((f) => f.area === "p5")} outcomes={S.outcomes} />
        <p className="small muted">Sources: {p.sources.map((s: string) => <code key={s}>{s} </code>)} · reproduce: <code>{mod.reproduce}</code> · {num(F.proposed)} trials in family <code>{F.run_id}.discovery</code></p>
      </section>
    </>
  );
}
