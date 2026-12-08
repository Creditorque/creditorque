/* eslint-disable @typescript-eslint/no-explicit-any */
import Link from "next/link";
import { site } from "@/lib/data";
import { pct } from "@/lib/format";
import { Icon, type IconName } from "@/components/Icon";
import { CauseBars, KnownByT, CandidateStrip, ScoreBands, TradeZones, ReturnPaths } from "@/components/FlywheelDemo";

export const metadata = { title: "Prototype results" };

// Evidence · Prototype results (ADR-0049): the loop run on a simulated market, one sentence, one
// chart and one result per stage, for a PM or a team lead. Every step, table and limit is in the
// appendix (/flywheel/detail/, /notebook/flywheel/).
function Stage({ id, k, n, name, icon, job, chartTitle, takeaway, children }: {
  id: string; k: string; n: string; name: string; icon: IconName; job: string;
  chartTitle: string; takeaway: React.ReactNode; children: React.ReactNode;
}) {
  return (
    <section id={id} className={`panel stage k-${k}`}>
      <div className="stage-text">
        <div className="stage-head">
          <span className="ax-ico"><Icon name={icon} size={20} /></span>
          <div><span className="ax-role">{n}</span><h2>{name}</h2></div>
        </div>
        <p className="stage-job">{job}</p>
        <p className="stage-take">{takeaway}</p>
        <Link href={`/flywheel/detail/#${id}`} className="cap-more">Full detail <Icon name="arrow" size={14} /></Link>
      </div>
      <figure className="stage-fig">
        <figcaption>{chartTitle}</figcaption>
        {children}
      </figure>
    </section>
  );
}

export default function HowItWorks() {
  const F = site().flywheel, D = F?.demo;
  if (!D) return <p>No walk-through yet: run <code>scripts/flywheel_demo.py</code> on an acceptance run.</p>;
  const A = F.acceptance, W = D.world, real = W.rate[W.factor], P = D.params;
  const passed = D.explore.filter((c: any) => c.passed), N = D.explore.length;
  const top = D.signal.bands[D.signal.bands.length - 1], low = D.signal.bands[0];
  const last = D.live.net.length - 1, PM = D.pm;
  const ok = Object.values(A.conditions).filter(Boolean).length, all = Object.keys(A.conditions).length;
  return (
    <>
      <section className="brief-head">
        <span className="label">Evidence · prototype results</span>
        <h1>The loop, run on a simulated market</h1>
        <p className="lede">We built a credit market where the true causes of downgrades are known, then let the loop
          run once a quarter: know, signal, test, invest, learn. Because the answers are known, every claim can be checked.</p>
        <div className="pills">
          <span className="tg tg-led"><Icon name="database" size={13} />{D.issuers} issuers, {D.quarters} quarters</span>
          <span className="tg tg-sign"><Icon name="refresh" size={13} />{D.turns} turns of the loop</span>
          <span className="tg tg-check"><Icon name="shield" size={13} />{ok} of {all} tests passed over {A.seeds} markets</span>
        </div>
      </section>

      <Stage id="world" k="learn" n="The test track" name="Simulated Market" icon="database"
        job="An exam with an answer key: rising leverage and some market shocks cause downgrades. Ten decoy fields cause nothing."
        chartTitle="Downgraded within a year, by how fast the field rose"
        takeaway={<>Fastest-rising leverage: <b>{pct(real[real.length - 1], 1)}</b> downgraded. Slowest: <b>{pct(real[0], 1)}</b>. The decoy shows no pattern.</>}>
        <CauseBars w={W} />
      </Stage>

      <Stage id="know" k="knowledge" n="Stage 1 · Know" name="Knowledge Engine" icon="book"
        job="Every record carries the day it became public, so no decision can read the future."
        chartTitle="What a decision on day t is allowed to read"
        takeaway={<>Over {A.seeds} markets, <b>{A.traces.early}</b> outcomes were visible early.</>}>
        <KnownByT />
      </Stage>

      <Stage id="signal" k="signals" n="Stage 2 · Signal" name="Signal Forge" icon="activity"
        job={`Makes ${N} candidate signals from financials, spreads and text.`}
        chartTitle="Did high scores mean more downgrades?"
        takeaway={<>By the leverage signal, scored above {pct(top.lo)}: <b>{pct(top.rate, 1)}</b> downgraded. Below {pct(low.hi)}: <b>{pct(low.rate, 1)}</b>.</>}>
        <ScoreBands s={D.signal} />
      </Stage>

      <Stage id="explore" k="studio" n="Stage 3 · Test" name="Agent Studio" icon="bot"
        job="The Evaluator (the referee every idea must pass) tests each candidate on unseen periods. The more it tries, the higher the bar."
        chartTitle={`${N} candidates, ${passed.length} passed`}
        takeaway={<><b>{passed.length}</b> of {N} passed. {passed.every((c: any) => c.caused) ? "No decoy passed." : "A decoy passed."}</>}>
        <CandidateStrip rows={D.explore} pPass={D.p_pass} />
      </Stage>

      <Stage id="invest" k="credit" n="Stage 4 · Invest" name="Systematic Credit" icon="briefcase"
        job={`Holds less of a name only when its downgrade risk covers trading costs, within limits per name, per theme (${pct(P.theme_cap, 1)} of the book) and on turnover.`}
        chartTitle="What the book does at each excess over the average rate"
        takeaway={<>Only <b>{pct(D.signal.zones.underweight)}</b> of the leverage signal&apos;s scores were high enough to trade. Largest weight on one theme: <b>{pct(D.live.theme_weight, 2)}</b>.</>}>
        <TradeZones d={D} />
      </Stage>

      <Stage id="learn" k="learn" n="Stage 5 · Learn" name="Outcomes" icon="refresh"
        job="A year later, checks each decision against what happened and feeds it back."
        chartTitle="Return against the benchmark, after costs, cumulative"
        takeaway={<>The book ended <b>{pct(D.live.net[last], 2)}</b> ahead of its benchmark. With the leverage cause switched off: <b>{pct(D.stopped.net[last], 2)}</b>. The signals that read it were withdrawn from turn {D.stopped.stop_turn}.</>}>
        <ReturnPaths live={D.live} stopped={D.stopped} />
      </Stage>

      <section id="pm" className="panel k-knowledge">
        <div className="panel-head">
          <div><span className="label">The person in the loop</span><h2>A PM&apos;s rule sits the same exam</h2></div>
          <Link href="/flywheel/detail/#pm" className="cap-more">Full detail <Icon name="arrow" size={14} /></Link>
        </div>
        <p className="stage-job">A scripted PM states {PM.skills.length} rules of thumb. Each trades only after the Evaluator approves it.</p>
        <div className="tw"><table><tbody>
          <tr><th>The PM&apos;s rule</th><th>Verdict</th><th>Downgraded after it fired</th><th>Same issuers, otherwise</th></tr>
          {PM.skills.map((k: any) => (
            <tr key={k.id}>
              <td>{k.text}</td>
              <td><span className={`chip c-${k.approved ? "PASS" : "REJECT"}`}>{k.approved ? "approved" : "rejected"}</span></td>
              <td>{pct(k.rate_fired, 1)}</td><td>{pct(k.rate_not_fired, 1)}</td>
            </tr>
          ))}
        </tbody></table></div>
      </section>

      <section className="grid two">
        <div className="card"><h3>What this shows</h3>
          {ok === all ? <ul>
            <li>The five steps run as one loop.</li>
            <li>It finds the real cause, rejects the decoys and never reads the future.</li>
            <li>A signal that stops working is withdrawn.</li>
          </ul> : <p>{all - ok} of {all} tests failed in this run; see <Link href="/notebook/flywheel/">the acceptance tests</Link>.</p>}
        </div>
        <div className="card"><h3>What it does not show</h3><ul>
          <li>The market is simulated and its causes are strong on purpose: this tests the machine, not a strategy.</li>
          <li>The PM and every agent are scripts.</li>
          <li>The charts show one market of {A.seeds}; the tests cover all {A.seeds}.</li>
          <li>The limit on any one theme about halves the return over the {A.seeds} markets and is not shown to prevent a loss.</li>
          <li>The check that withdraws a signal can also withdraw one that still works.</li>
        </ul>
        <Link href="/appendix/" className="cap-more">Every limit, in the appendix <Icon name="arrow" size={14} /></Link></div>
      </section>

      <section>
        <p className="small muted">Source: <code>{F.source.replace("summary", "demo")}</code>, market {D.seed} of the run of commit <span className="mono">{D.commit}</span>.
          {" "}Full detail: <Link href="/flywheel/detail/">the loop step by step →</Link> <Link href="/notebook/flywheel/">the acceptance tests →</Link></p>
      </section>
    </>
  );
}
