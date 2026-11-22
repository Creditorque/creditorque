/* eslint-disable @typescript-eslint/no-explicit-any */
import { site } from "@/lib/data";
import { Chip, num, when } from "@/lib/format";
import { StepPanel } from "@/components/charts";

export const metadata = { title: "Progress" };

const RESEARCH_MODULES = 7;
const sum = (o: Record<string, number>) => Object.values(o || {}).reduce((a, b) => a + b, 0);
const short = (v: string) => v.replace(/^.*_v/, "v");

function Step({ s }: { s: any }) {
  if (s.skipped) return <Chip cls="plain">{s.id}: skipped</Chip>;
  return <Chip cls={s.exit === 0 ? "PASS" : "REJECT"}>{s.id} {s.exit === 0 ? "" : `exit ${s.exit}`}</Chip>;
}

export default function Progress() {
  const S = site(), C = S.capability;
  if (!C || !C.releases.length) return <p>No capability history yet: run <code>make capability</code> in a checkout with release tags.</p>;
  const R: any[] = C.releases, runs: any[] = [...C.runs].reverse();
  const labels = R.map((r) => short(r.version));
  const series: [string, number[], string?][] = [
    [`Modules with a reproduce command (of ${RESEARCH_MODULES})`, R.map((r) => r.modules.length)],
    ["Ideas judged by the referee", R.map((r) => r.trials), "Every backtest or signal counts, including the rejected ones."],
    ["Ideas the referee passed", R.map((r) => r.verdicts.PASS || 0), "Volume is not results: compare with the panel above."],
    ["Test functions", R.map((r) => r.test_functions)],
    ["Lessons recorded (findings)", R.map((r) => sum(r.findings))],
    ["Decision records", R.map((r) => r.decisions)],
  ];
  return (
    <>
      <section>
        <span className="label">Lab Notebook · Progress</span>
        <h1>What the platform could do at each release</h1>
        <p className="lede">Each release is a tagged commit. The counts below are read from the files committed at
          that tag, so they show what existed then, not what was rerun later. Separately, every end-to-end run
          (every module&apos;s reproduce command, then the tests) is logged with what passed and how long it took.</p>
      </section>
      <section className="card plain">
        <span className="label">In plain words</span>
        <p style={{ margin: 0 }}>This page is the platform&apos;s growth chart. Over {R.length} releases it went from an empty
          scaffold to {R[R.length - 1].modules.length} working modules and {num(R[R.length - 1].trials)} ideas tested.
          More ideas tested is not the same as more ideas that work: the referee passed {R[R.length - 1].verdicts.PASS || 0} of
          them, and the page shows both so the growth is not oversold.</p>
      </section>
      <section>
        <h2>By release</h2>
        <div className="grid">{series.map(([t, v, note]) => <StepPanel key={t} title={t} labels={labels} values={v} note={note} />)}</div>
        <div className="tw" style={{ marginTop: 14 }}><table><tbody>
          <tr><th>Release</th><th>What it added</th><th>Modules</th><th className="num">Ideas judged</th><th className="num">Passed</th><th className="num">Tests</th><th className="num">Findings</th><th className="num">Decisions</th></tr>
          {[...R].reverse().map((r) => (
            <tr key={r.version}>
              <td className="mono small">{r.version}<div className="muted">{r.commit}</div></td>
              <td className="small">{r.title}</td>
              <td className="small">{r.modules.join(", ") || "—"}</td>
              <td className="num">{num(r.trials)}</td>
              <td className="num">{num(r.verdicts.PASS || 0)}</td>
              <td className="num">{num(r.test_functions)}</td>
              <td className="num">{num(sum(r.findings))}</td>
              <td className="num">{num(r.decisions)}</td>
            </tr>
          ))}
        </tbody></table></div>
        <p className="small muted" style={{ margin: 0 }}>A module counts once its reproduce entry point is committed. Ideas judged
          are the referee&apos;s reports (the Trials page); tests are test functions, before parametrization. Counts measure
          what was built, not how good the research is (ADR-0032).</p>
      </section>
      <section>
        <h2>End-to-end runs</h2>
        {runs.length === 0 ? <p className="muted">No end-to-end run logged yet: <code>make e2e</code> adds one.</p> : (
          <div className="tw"><table><tbody>
            <tr><th>Run (ET)</th><th>Commit</th><th>Modules</th><th>Tests</th><th className="num">Minutes</th><th>Tracked files changed</th></tr>
            {runs.map((r) => (
              <tr key={r.ran_at + r.commit}>
                <td className="mono small">{when(r.ran_at)}</td>
                <td className="mono small">{r.commit}{r.dirty_before.length ? <div className="muted">+{r.dirty_before.length} uncommitted</div> : null}</td>
                <td><div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>{r.steps.map((s: any) => <Step key={s.id} s={s} />)}</div></td>
                <td className="small"><Chip cls={r.tests.exit === 0 ? "PASS" : "REJECT"}>{r.tests.summary || `exit ${r.tests.exit}`}</Chip></td>
                <td className="num">{((r.tests.seconds + r.steps.reduce((a: number, s: any) => a + (s.seconds || 0), 0)) / 60).toFixed(1)}</td>
                <td className="small">{r.changed_files.length ? <details><summary>{r.changed_files.length} files</summary><span className="mono">{r.changed_files.join(" ")}</span></details> : "none"}</td>
              </tr>
            ))}
          </tbody></table></div>
        )}
        <p className="small muted">A run that changes tracked files did not reproduce them byte for byte; reports that
          record a run time or commit change on every run. Reproduce: <code>make e2e</code> (add <code>OFFLINE=1</code> to skip
          the public-data fetch) · snapshots: <code>make capability</code>.</p>
      </section>
    </>
  );
}
