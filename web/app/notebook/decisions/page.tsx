import { site } from "@/lib/data";
import { Chip } from "@/lib/format";

export const metadata = { title: "Decisions · Credit Research Lab" };

export default function Decisions() {
  return (
    <>
      <section>
        <span className="label">Decision records</span>
        <h1>Decisions with real alternatives</h1>
        <p className="lede">Accepted records are never rewritten; a change of mind is a new record.
          Source: <code>docs/decisions/</code>.</p>
      </section>
      <section className="timeline">
        {site().decisions.map((d) => (
          <details className="card" key={d.id}>
            <summary><span className="caret">▸</span> <span className="mono small muted">ADR-{d.id}</span> <strong>{d.title}</strong>{" "}
              <Chip cls={d.status.startsWith("accepted") ? "worked" : "plain"}>{d.status}</Chip></summary>
            {/* Rendered at export time from the repository's own markdown (site_export.md_to_html). */}
            <div className="prose" dangerouslySetInnerHTML={{ __html: d.html }} />
          </details>
        ))}
      </section>
    </>
  );
}
