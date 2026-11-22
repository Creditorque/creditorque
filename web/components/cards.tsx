import type { Finding } from "@/lib/data";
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

export function Expectations({ e }: { e: Record<string, boolean> }) {
  return (
    <ul className="prose" style={{ listStyle: "none", padding: 0, display: "grid", gap: 6, margin: 0 }}>
      {Object.entries(e).map(([k, ok]) => <li key={k}><Chip cls={ok ? "PASS" : "FAIL"}>{ok ? "met" : "not met"}</Chip> {k}</li>)}
    </ul>
  );
}
