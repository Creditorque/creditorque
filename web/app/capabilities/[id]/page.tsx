import Link from "next/link";
import { notFound } from "next/navigation";
import type { Metadata } from "next";
import { site } from "@/lib/data";
import { capabilities } from "@/lib/capabilities";
import { Chip } from "@/lib/format";
import { Icon } from "@/components/Icon";
import { KnowledgeDetail, KnowledgeLayer } from "@/components/KnowledgeLayer";
import { StudioLoop } from "@/components/Platform";
import { CreditAgents, CreditDetail } from "@/components/CreditAgents";
import { FlywheelStage, PrototypeSetup, StudioTeams, type StageId } from "@/components/FlywheelStages";
import { CapTabs } from "@/components/CapTabs";

type Props = { params: Promise<{ id: string }> };

export function generateStaticParams() {
  return capabilities(site()).map((c) => ({ id: c.id }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { id } = await params;
  const c = capabilities(site()).find((x) => x.id === id);
  return { title: c ? c.name : undefined };
}

// A capability for a PM or a team lead (ADR-0049, ADR-0051): what it gives the PM, its status and
// the problem it answers; then three tabs, one shown at a time. Methodology: what it does, how it
// works, its components and the steps inside its prototype stage, with the design detail folded. Experiments: what was run and
// what came out, on the simulated market and on public data. Evaluation: every measure, every risk
// and its control, the honest limit and what is next.
export default async function CapabilityPage({ params }: Props) {
  const { id } = await params;
  const C = capabilities(site());
  const i = C.findIndex((c) => c.id === id);
  if (i < 0) notFound();
  const c = C[i], prev = C[(i + C.length - 1) % C.length], next = C[(i + 1) % C.length];
  const stage = c.id as StageId;

  const method = (
    <>
      {c.id === "studio" && (
        <section className="panel k-studio">
          <div><span className="label">Components</span><h2>A smaller loop inside the Studio</h2></div>
          <StudioLoop />
        </section>
      )}
      {c.id === "knowledge" && <KnowledgeLayer />}
      {c.id === "credit" && <CreditAgents />}
      <FlywheelStage id={stage} part="method" />
      <details className="more">
        <summary>Design detail: what it does, how it works{c.id === "knowledge" ? ", the target and the core record" : c.id === "credit" ? ", agent levels and how they will be judged" : ""}</summary>
        <section className="two">
          <div className="card"><span className="label">What it does</span><ul>{c.delivers.map((d) => <li key={d}>{d}</li>)}</ul></div>
          <div className="card"><span className="label">How it works</span><ol className="flow">{c.how.map((h) => <li key={h}>{h}</li>)}</ol></div>
        </section>
        {c.id === "knowledge" && <KnowledgeDetail />}
        {c.id === "credit" && <CreditDetail />}
      </details>
    </>
  );

  const experiments = (
    <>
      <section>
        <h2>On a simulated market</h2>
        <PrototypeSetup />
      </section>
      <FlywheelStage id={stage} part="result" />
      {c.id === "studio" && <StudioTeams />}
      <section>
        <h2>On public data</h2>
        <div className="card"><div className="ev">{c.evidence.map(([big, note]) => (
          <div key={note}><div className="big">{big}</div><p className="small">{note}</p></div>
        ))}</div></div>
        {c.links.length > 0 && (
          <p className="small">{c.links.map(([h, t], k) => (
            <span key={h}>{k > 0 && " · "}<Link href={h}>{t} →</Link></span>
          ))} · <Link href="/flywheel/detail/">The whole prototype loop →</Link></p>
        )}
      </section>
    </>
  );

  const evaluation = (
    <>
      <section className="card">
        <span className="label">Every measure</span>
        <div className="tw"><table>
          <thead><tr><th>Measure</th><th>Result</th></tr></thead>
          <tbody>{c.evals.map(([m, v]) => <tr key={m}><td>{m}</td><td>{v}</td></tr>)}</tbody>
        </table></div>
      </section>
      <section className="card">
        <span className="label">Every risk and its control</span>
        <div className="tw"><table>
          <thead><tr><th>Risk</th><th>Control</th><th>Status</th></tr></thead>
          <tbody>{c.risks.map(([r, ctl, st]) => (
            <tr key={r}><td>{r}</td><td>{ctl}</td><td><Chip cls={st === "built" ? "worked" : "plain"}>{st}</Chip></td></tr>
          ))}</tbody>
        </table></div>
      </section>
      <section><p className="limit"><b>Honest limit.</b> {c.limit}</p></section>
      <section>
        <span className="label">Next</span>
        <ul className="nextl">{c.next.map((x) => <li key={x}>{x}</li>)}</ul>
      </section>
    </>
  );

  return (
    <>
      <section className="hero">
        <span className="label">Capability {c.n} of {C.length} · {c.sub}</span>
        <h1>{c.name}</h1>
        <p className="lede tagline">{c.tagline}</p>
        <div><Chip cls={c.status[0]}>Status: {c.status[1]}</Chip></div>
      </section>

      <section className="two">
        <div className="card"><span className="label">What the PM gets</span>
          <p className={`ax-pm k-${c.id}`}><Icon name="user" size={14} /><span>{c.forPM}</span></p></div>
        <div className="card"><span className="label">The problem</span><p>{c.problem}</p></div>
      </section>

      <CapTabs tabs={[
        { id: "methodology", label: "Methodology", note: "What it does and how", body: method },
        { id: "experiments", label: "Experiments", note: "What was run, what came out", body: experiments },
        { id: "evaluation", label: "Evaluation", note: "Measures, risks, limits", body: evaluation },
      ]} />

      <nav className="pager">
        <Link href={`/capabilities/${prev.id}/`}>← {prev.n} {prev.name}</Link>
        <Link href={`/capabilities/${next.id}/`}>{next.n} {next.name} →</Link>
      </nav>
    </>
  );
}
