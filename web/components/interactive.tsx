"use client";
// The notebook's interactive views: filters and expandable rows. State stays in the page.
import { Fragment, useState } from "react";
import Link from "next/link";
import type { Entry, Finding, Trial } from "@/lib/data";
import { Chip, Signed, fmt, when } from "@/lib/format";
import { Findings } from "./cards";
import { Sparkline } from "./charts";

function Filters<T extends string>({ opts, cur, set, label }: {
  opts: T[]; cur: T; set: (v: T) => void; label: (v: T) => string;
}) {
  return (
    <div className="filters">
      {opts.map((o) => <button key={o} className={o === cur ? "on" : ""} onClick={() => set(o)}>{label(o)}</button>)}
    </div>
  );
}

export function JourneyView({ findings, outcomes }: { findings: Finding[]; outcomes: Record<string, string> }) {
  const [outcome, setOutcome] = useState("all");
  const [area, setArea] = useState("all");
  const areas = ["all", ...new Set(findings.map((f) => f.area))];
  const list = findings.filter((f) => (outcome === "all" || f.outcome === outcome) && (area === "all" || f.area === area));
  const gist = (k: string) => findings.filter((f) => f.outcome === k).map((f) => (
    <li key={f.id}><span className="mono small">{f.id}</span> {f.gist}</li>
  ));
  return (
    <>
      <section>
        <span className="label">Evidence · what worked, what did not</span>
        <h1>What we tried, what worked, what did not</h1>
        <p className="lede">Each finding is one idea with its outcome and the lesson. Failed and rejected
          ideas stay on the record; they are results too. Source: <code>docs/findings.toml</code>; full
          narrative in the <Link href="/notebook/journal/">journal</Link>.</p>
      </section>
      <section className="gists">
        <div className="card"><div><Chip cls="worked">What works</Chip></div><ul>{gist("worked")}</ul></div>
        <div className="card"><div><Chip cls="failed">What does not</Chip></div><ul>{gist("failed")}</ul></div>
      </section>
      <section>
        <Filters opts={["all", ...Object.keys(outcomes)]} cur={outcome} set={setOutcome} label={(k) => (k === "all" ? "All outcomes" : outcomes[k])} />
        <Filters opts={areas} cur={area} set={setArea} label={(a) => (a === "all" ? "All areas" : a)} />
        <p className="small muted" style={{ margin: 0 }}>{list.length} of {findings.length} findings, in the order they were recorded.</p>
        <Findings list={list} outcomes={outcomes} />
      </section>
    </>
  );
}

function TrialDetail({ t }: { t: Trial }) {
  const m = t.metrics;
  return (
    <tr className="detail"><td colSpan={8}><div style={{ display: "grid", gap: 10 }}>
      <div><span className="label">Hypothesis</span><div>{t.hypothesis}</div></div>
      <div><span className="label">Verdict reasons</span><ul style={{ margin: "4px 0" }}>{t.reasons.map((r) => <li key={r}>{r}</li>)}</ul></div>
      <div><span className="label">Bias checks</span><div className="tw"><table><tbody>
        {t.bias_checks.map((c) => <tr key={c.name}><td>{c.name}</td><td><Chip cls={c.status}>{c.status}</Chip></td><td className="small">{c.reason}</td></tr>)}
      </tbody></table></div></div>
      {t.equity_curve
        ? <div><span className="label">Net equity curve (growth of 1)</span><Sparkline ec={t.equity_curve} /></div>
        : <div><span className="label">Signal skill (probability forecast, no returns)</span>
            <div>Brier skill vs reference <Signed v={m.bss} d={3} /> [{fmt(m.bss_ci?.[0], 3)}, {fmt(m.bss_ci?.[1], 3)}] · AUC {fmt(m.auc, 3)} · {fmt(m.n, 0)} predictions</div></div>}
      <div className="small muted">Commit <span className="mono">{t.git_commit}</span>{t.git_dirty ? " (dirty tree)" : ""} · reported {t.reported_at.slice(0, 16)} UTC · report <code>{t.report}</code> · {m.n_trials_project != null
        ? `DSR across the project ${fmt(m.dsr_project)} (${m.n_trials_project} trials)`
        : `${fmt(m.n_trials, 0)} trials in the family`}</div>
    </div></td></tr>
  );
}

export function TrialsView({ trials }: { trials: Trial[] }) {
  const [mod, setMod] = useState("all");
  const [verdict, setVerdict] = useState("all");
  const [open, setOpen] = useState<Set<string>>(new Set());
  const toggle = (id: string) => setOpen((s) => { const n = new Set(s); if (n.has(id)) n.delete(id); else n.add(id); return n; });
  const list = trials.filter((t) => (mod === "all" || t.module === mod) && (verdict === "all" || t.verdict === verdict));
  return (
    <>
      <section>
        <span className="label">Experiment ledger</span>
        <h1>Every trial and its verdict</h1>
        <p className="lede">Each row is a trial registered in the ledger before it ran and judged by the
          Evaluator (p2). Click a row for the reasons, bias checks and net equity curve.</p>
      </section>
      <section>
        <Filters opts={["all", ...new Set(trials.map((t) => t.module))]} cur={mod} set={setMod} label={(m) => (m === "all" ? "All modules" : m)} />
        <Filters opts={["all", ...new Set(trials.map((t) => t.verdict))]} cur={verdict} set={setVerdict} label={(v) => (v === "all" ? "All verdicts" : v)} />
        <div className="tw"><table id="trials"><tbody>
          <tr><th>Trial</th><th>Verdict</th><th className="num">Net SR</th><th className="num">Gross SR</th><th className="num">DSR</th><th className="num">PBO</th><th className="num">Turnover/yr</th><th className="num">Months</th></tr>
          {list.map((t) => (
            <Fragment key={t.trial_id}>
              <tr className="click" onClick={() => toggle(t.trial_id)}>
                <td className="mono small">{t.trial_id}</td><td><Chip cls={t.verdict}>{t.verdict}</Chip></td>
                <td className="num"><Signed v={t.metrics.sharpe_ann_sqrt_q} /></td><td className="num"><Signed v={t.metrics.gross_sharpe_ann} /></td>
                <td className="num">{fmt(t.metrics.dsr)}</td>
                <td className="num">{t.metrics.pbo === null && t.metrics.pbo_status ? t.metrics.pbo_status : fmt(t.metrics.pbo)}</td>
                <td className="num">{fmt(t.metrics.turnover_ann, 1)}</td><td className="num">{fmt(t.metrics.T, 0)}</td>
              </tr>
              {open.has(t.trial_id) && <TrialDetail t={t} />}
            </Fragment>
          ))}
        </tbody></table></div>
        <p className="small muted">Signal trials (p3) forecast probabilities and have no returns: their skill is in the row&apos;s detail. Net SR: annualized Sharpe after costs (√12). DSR: Deflated Sharpe ratio within the trial&apos;s family. PBO: probability of backtest overfitting across the family.</p>
      </section>
    </>
  );
}

export function JournalView({ entries }: { entries: Entry[] }) {
  const [tag, setTag] = useState("all");
  const list = entries.filter((e) => tag === "all" || e.tags.includes(tag)).slice().reverse();
  return (
    <>
      <section>
        <span className="label">Engineering journal</span>
        <h1>How the build evolved, step by step</h1>
        <p className="lede">Written as the work happened; entries are never edited, only corrected by later
          ones. Most recently recorded first. Source: <code>docs/journal.md</code>.</p>
        <Filters opts={["all", ...new Set(entries.flatMap((e) => e.tags))]} cur={tag} set={setTag} label={(t) => (t === "all" ? "All tags" : t)} />
      </section>
      <section className="timeline">
        {list.map((e) => (
          <details className="card" key={e.date + e.title}>
            <summary><span className="caret">▸</span> <span className="small muted mono">{when(e.date)}</span> <strong>{e.title}</strong>
              <span>{e.tags.map((t) => <span key={t}> <span className={`chip c-${t === "failure" ? "failed" : "plain"}`}>{t}</span></span>)}</span></summary>
            {/* Rendered at export time from the repository's own markdown (site_export.md_to_html). */}
            <div className="prose" dangerouslySetInnerHTML={{ __html: e.html }} />
          </details>
        ))}
      </section>
    </>
  );
}
