import Link from "next/link";
import { notFound } from "next/navigation";
import type { Metadata } from "next";
import { site } from "@/lib/data";
import { capabilities } from "@/lib/capabilities";
import { Chip } from "@/lib/format";
import { Icon } from "@/components/Icon";
import { KnowledgeLayer } from "@/components/KnowledgeLayer";
import { StudioLoop } from "@/components/Platform";
import { CreditAgents } from "@/components/CreditAgents";

type Props = { params: Promise<{ id: string }> };

export function generateStaticParams() {
  return capabilities(site()).map((c) => ({ id: c.id }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { id } = await params;
  const c = capabilities(site()).find((x) => x.id === id);
  return { title: c ? c.name : undefined };
}

export default async function CapabilityPage({ params }: Props) {
  const { id } = await params;
  const C = capabilities(site());
  const i = C.findIndex((c) => c.id === id);
  if (i < 0) notFound();
  const c = C[i], prev = C[(i + C.length - 1) % C.length], next = C[(i + 1) % C.length];
  return (
    <>
      <section className="hero">
        <Link className="small" href="/">← All capabilities</Link>
        <span className="label">{c.role} · {c.sub}</span>
        <h1>{c.name}</h1>
        <p className="lede tagline">{c.tagline}</p>
        <div><Chip cls={c.status[0]}>{c.status[1]}</Chip></div>
      </section>
      <section className="two">
        <div className="card"><span className="label">The problem</span><p>{c.problem}</p></div>
        <div className="card"><span className="label">What it does</span><ul>{c.delivers.map((d) => <li key={d}>{d}</li>)}</ul></div>
      </section>
      <section>
        <span className="label">What the PM gets</span>
        <p className={`ax-pm k-${c.id}`}><Icon name="user" size={14} /><span>{c.forPM}</span></p>
      </section>
      {c.id === "studio" && (
        <section className="panel k-studio">
          <div><span className="label">Components</span><h2>A smaller flywheel</h2></div>
          <StudioLoop />
        </section>
      )}
      {c.id === "knowledge" && <KnowledgeLayer />}
      {c.id === "credit" && <CreditAgents />}
      <section>
        <span className="label">How it works</span>
        <ol className="flow">{c.how.map((h) => <li key={h}>{h}</li>)}</ol>
      </section>
      <section className="two">
        <div className="card"><span className="label">How we evaluate it</span>
          <div className="tw"><table>
            <thead><tr><th>Measure</th><th>Prototype</th></tr></thead>
            <tbody>{c.evals.map(([m, v]) => <tr key={m}><td>{m}</td><td>{v}</td></tr>)}</tbody>
          </table></div></div>
        <div className="card"><span className="label">Risks and controls</span>
          <div className="tw"><table>
            <thead><tr><th>Risk</th><th>Control</th><th>Status</th></tr></thead>
            <tbody>{c.risks.map(([r, ctl, st]) => (
              <tr key={r}><td>{r}</td><td>{ctl}</td><td><Chip cls={st === "built" ? "worked" : "plain"}>{st}</Chip></td></tr>
            ))}</tbody>
          </table></div></div>
      </section>
      <section>
        <span className="label">Prototype evidence</span>
        <div className="ev">{c.evidence.map(([big, note]) => (
          <div className="card" key={note}><div className="big">{big}</div><p>{note}</p></div>
        ))}</div>
        <p className="limit"><b>Honest limit.</b> {c.limit}</p>
      </section>
      <section>
        <span className="label">Next</span>
        <ul className="nextl">{c.next.map((x) => <li key={x}>{x}</li>)}</ul>
        {c.links.length > 0 && (
          <p className="small">{c.links.map(([h, t], k) => (
            <span key={h}>{k > 0 && " · "}<Link href={h}>{t} →</Link></span>
          ))}</p>
        )}
      </section>
      <nav className="pager">
        <Link href={`/capabilities/${prev.id}/`}>← {prev.n} {prev.name}</Link>
        <Link href={`/capabilities/${next.id}/`}>{next.n} {next.name} →</Link>
      </nav>
    </>
  );
}
