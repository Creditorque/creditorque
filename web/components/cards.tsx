import Link from "next/link";
import type { Finding, Module } from "@/lib/data";
import { Chip, when } from "@/lib/format";

export function FindingCard({ f, outcomes }: { f: Finding; outcomes: Record<string, string> }) {
  return (
    <article className={`card finding o-${f.outcome}`}>
      <div className="meta">
        <Chip cls={f.outcome}>{outcomes[f.outcome]}</Chip><span className="mono">{f.id}</span>
        <span>{when(f.date)}</span><span className="chip c-plain">{f.area}</span>
      </div>
      <h3>{f.title}</h3>
      <div className="gist">{f.gist}</div>
      <details>
        <summary className="small muted"><span className="caret">▸</span> What was tried and what happened</summary>
        <dl style={{ marginTop: 8 }}>
          <dt>Tried</dt><dd>{f.tried}</dd><dt>Result</dt><dd>{f.result}</dd>
          <dt>Evidence</dt><dd>{f.evidence.map((e) => <code key={e}>{e} </code>)}</dd>
        </dl>
      </details>
    </article>
  );
}

export function Findings({ list, outcomes }: { list: Finding[]; outcomes: Record<string, string> }) {
  return <div className="timeline">{list.map((f) => <FindingCard key={f.id} f={f} outcomes={outcomes} />)}</div>;
}

const PAGE: Record<string, string> = { p1: "/notebook/p1/", p2: "/notebook/p2/", p3: "/notebook/p3/", p4: "/notebook/p4/" };

export function ModuleCard({ m }: { m: Module }) {
  const v = Object.entries(m.verdicts || {});
  const page = PAGE[m.id];
  return (
    <div className="card">
      <div className="label">{m.id} · {m.milestone}</div>
      <h3>{page ? <Link href={page}>{m.name}</Link> : m.name}</h3>
      <div><Chip cls={m.status === "planned" ? "plain" : "caught"}>{m.status}</Chip></div>
      <p className="small muted" style={{ margin: 0 }}>{m.summary}</p>
      {v.length > 0 && <div className="filters">{v.map(([k, n]) => <Chip key={k} cls={k}>{n} {k}</Chip>)}</div>}
      {m.reproduce && <code className="small">{m.reproduce}</code>}
    </div>
  );
}

export function Expectations({ e }: { e: Record<string, boolean> }) {
  return (
    <ul className="prose" style={{ listStyle: "none", padding: 0, display: "grid", gap: 6, margin: 0 }}>
      {Object.entries(e).map(([k, ok]) => <li key={k}><Chip cls={ok ? "PASS" : "FAIL"}>{ok ? "met" : "not met"}</Chip> {k}</li>)}
    </ul>
  );
}
