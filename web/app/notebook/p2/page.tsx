/* eslint-disable @typescript-eslint/no-explicit-any */
import { site } from "@/lib/data";
import { Chip } from "@/lib/format";
import { Findings } from "@/components/cards";
import { CalTable } from "@/components/charts";

export const metadata = { title: "p2 Evaluator · Credit Research Lab" };

export default function P2() {
  const S = site(), d = S.p2_demo;
  if (!d) return <p>No p2 demo report yet.</p>;
  const mod = S.modules.find((m) => m.id === "p2")!;
  const byCase: Record<string, { name: string; expected: string; seeds: any[] }> = {};
  d.cases.forEach((c: any) => (byCase[c.case] ||= { name: c.name, expected: c.expected, seeds: [] }).seeds.push(c));
  const first = Object.values(byCase)[0];
  return (
    <>
      <section>
        <span className="label">p2 · Research validation engine · {mod.status}</span>
        <h1>The Evaluator, tested on known answers</h1>
        <p className="lede">Before judging real research, the Evaluator was run on synthetic strategies
          whose truth is known: classic backtest cheats, a clean strategy, and pure noise to measure how
          often it is fooled. {d.seeds} seeds per case.</p>
      </section>
      <section>
        <h2>Demo cases</h2>
        <div className="tw"><table><tbody>
          <tr><th>Case</th><th>Expected</th>{first.seeds.map((s) => <th key={s.seed}>Seed {s.seed}</th>)}<th>Example</th></tr>
          {Object.entries(byCase).map(([k, c]) => (
            <tr key={k}><td>{k}. {c.name}</td><td><Chip cls={c.expected}>{c.expected}</Chip></td>
              {c.seeds.map((s) => <td key={s.seed} title={s.reasons.join("; ")}><Chip cls={s.verdict}>{s.verdict}</Chip></td>)}
              <td className="small">{c.seeds[0].headline}</td></tr>
          ))}
        </tbody></table></div>
      </section>
      <section>
        <h2>Calibration: how often does it PASS?</h2>
        <p className="small muted" style={{ margin: 0 }}>Share of {d.calibration.n_per_cell} simulated strategies that PASS, by true Sharpe. At true Sharpe 0 this is the false positive rate.</p>
        <CalTable cells={d.calibration.cells} />
      </section>
      <section>
        <h2>What building the Evaluator taught</h2>
        <Findings list={S.findings.filter((f) => f.area === "p2")} outcomes={S.outcomes} />
        <p className="small muted">Source: <code>reports/p2_demo/summary.json</code> · reproduce: <code>{mod.reproduce}</code></p>
      </section>
    </>
  );
}
