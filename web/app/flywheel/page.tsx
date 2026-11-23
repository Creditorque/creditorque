/* eslint-disable @typescript-eslint/no-explicit-any */
import Link from "next/link";
import { site } from "@/lib/data";
import { pct } from "@/lib/format";
import { Icon, type IconName } from "@/components/Icon";
import { PrototypeLoop, CauseBars, KnownByT, CandidateStrip, ScoreBands, TradeZones, ReturnPaths } from "@/components/FlywheelDemo";

export const metadata = { title: "How the flywheel works" };

// The short version: one sentence, one chart and one result per stage. Every step, table and
// limit is on /flywheel/detail/.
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
        <Link href={`/flywheel/detail/#${id}`} className="cap-more">The steps inside <Icon name="arrow" size={14} /></Link>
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
        <span className="label">Prototype · how it works</span>
        <h1>Five stages, one loop</h1>
        <p className="lede">Once a quarter the loop reads what is known, forecasts downgrades, tests its ideas, trades
          and checks the result. It runs on a simulated market where the true causes are known.</p>
        <div className="pills">
          <span className="tg tg-led"><Icon name="database" size={13} />{D.issuers} issuers, {D.quarters} quarters</span>
          <span className="tg tg-sign"><Icon name="refresh" size={13} />{D.turns} turns of the loop</span>
          <span className="tg tg-check"><Icon name="shield" size={13} />{ok} of {all} tests passed over {A.seeds} markets</span>
        </div>
      </section>

      <section className="panel">
        <div className="panel-head">
          <div><span className="label">The overall flow</span><h2>What happens every quarter</h2></div>
          <Link href="/flywheel/detail/" className="cap-more">The detailed version <Icon name="arrow" size={14} /></Link>
        </div>
        <div className="fw-wrap">
          <PrototypeLoop issuers={D.issuers} turns={D.turns} />
          <ol className="fw-list">
            {([["knowledge", "Know", "Knowledge Engine", "Keeps what was public on each day."],
              ["signals", "Signal", "Signal Forge", "Turns data into downgrade probabilities."],
              ["studio", "Explore", "Autonomous Agent Studio", "Tests every idea and approves few."],
              ["credit", "Invest", "Systematic Credit", "Trades only where it covers the cost."],
              ["learn", "Learn", "Outcomes", "Checks the result a year later and writes it back."]] as [string, string, string, string][]).map(([k, h, name, d], i) => (
              <li key={h} className={`k-${k}`}><span className="fw-n">{i + 1}</span><span><span><b>{name}</b><span className="fw-verb">{h}</span></span><span className="fw-d">{d}</span></span></li>
            ))}
          </ol>
        </div>
      </section>

      <Stage id="world" k="learn" n="The test track" name="Simulated Market" icon="database"
        job="An exam with an answer key: rising leverage and shocks on some market themes cause downgrades. Ten decoy fields and one decoy theme cause nothing."
        chartTitle="Downgraded within a year, by how fast the field rose"
        takeaway={<>Fastest-rising leverage: <b>{pct(real[real.length - 1], 1)}</b> downgraded. Slowest: <b>{pct(real[0], 1)}</b>. The decoy shows no pattern.</>}>
        <CauseBars w={W} />
      </Stage>

      <Stage id="know" k="knowledge" n="Stage 1 · Know" name="Knowledge Engine" icon="book"
        job="Every record carries the day it became public. A decision on day t reads nothing published later."
        chartTitle="What a decision on day t is allowed to read"
        takeaway={<>Over {A.seeds} markets, <b>{A.traces.early}</b> outcomes were visible early.</>}>
        <KnownByT />
      </Stage>

      <Stage id="signal" k="signals" n="Stage 2 · Signal" name="Signal Forge" icon="activity"
        job={`Makes ${N} candidate signals from financials, spreads and text. It forecasts; it does not judge.`}
        chartTitle="Did high scores mean more downgrades?"
        takeaway={<>By the leverage signal, scored above {pct(top.lo)}: <b>{pct(top.rate, 1)}</b> downgraded. Below {pct(low.hi)}: <b>{pct(low.rate, 1)}</b>.</>}>
        <ScoreBands s={D.signal} />
      </Stage>

      <Stage id="explore" k="studio" n="Stage 3 · Explore" name="Autonomous Agent Studio" icon="bot"
        job="Tests every candidate on periods it was not fitted on. The more it tries, the higher the bar."
        chartTitle={`${N} candidates, ${passed.length} passed`}
        takeaway={<><b>{passed.length}</b> of {N} passed. {passed.every((c: any) => c.caused) ? "No decoy passed." : "A decoy passed."}</>}>
        <CandidateStrip rows={D.explore} pPass={D.p_pass} />
      </Stage>

      <Stage id="invest" k="credit" n="Stage 4 · Invest" name="Systematic Credit" icon="briefcase"
        job={`Holds less of a name when its downgrade risk is high enough to cover trading costs. Three limits apply: per name, per theme (${pct(P.theme_cap, 1)} of the book) and on turnover.`}
        chartTitle="What the book does at each excess over the average rate"
        takeaway={<>Only <b>{pct(D.signal.zones.underweight)}</b> of the leverage signal&apos;s scores were high enough to trade. Largest weight on one theme: <b>{pct(D.live.theme_weight, 2)}</b>.</>}>
        <TradeZones d={D} />
      </Stage>

      <Stage id="learn" k="learn" n="Stage 5 · Learn" name="Outcomes" icon="refresh"
        job="A year later, compares each score and decision with what happened and writes it back to stage 1."
        chartTitle="Return against the benchmark, after costs, cumulative"
        takeaway={<>The book ended <b>{pct(D.live.net[last], 2)}</b> ahead of its benchmark. With the leverage cause switched off: <b>{pct(D.stopped.net[last], 2)}</b>. The Studio began withdrawing the signals that read it at turn {D.stopped.stop_turn}, and the rules on market shocks kept working.</>}>
        <ReturnPaths live={D.live} stopped={D.stopped} />
      </Stage>

      <section id="pm" className="panel k-knowledge">
        <div className="panel-head">
          <div><span className="label">The person in the loop</span><h2>A PM&apos;s rule sits the same exam</h2></div>
          <Link href="/flywheel/detail/#pm" className="cap-more">Insights and views <Icon name="arrow" size={14} /></Link>
        </div>
        <p className="stage-job">A scripted PM states {PM.skills.length} rules of thumb. Each is traded only after the judge approves it.</p>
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
        <div className="card"><h3>What this shows</h3><ul>
          <li>The five stages run as one loop.</li>
          <li>It finds the real cause and rejects the decoys.</li>
          <li>Nothing reads the future.</li>
          <li>A signal that stops working is withdrawn.</li>
        </ul></div>
        <div className="card"><h3>What it does not show</h3><ul>
          <li>The market is simulated; no real data is used.</li>
          <li>The planted causes are strong on purpose: this shows the machine, not a strategy.</li>
          <li>The PM and every agent are scripts.</li>
          <li>The theme limit about halves the return over the {A.seeds} markets and is not shown to prevent a loss.</li>
          <li>The check that withdraws a signal can also withdraw one that still works.</li>
          <li>The charts are one market of {A.seeds}, chosen as the first where the causes were found and the rules approved; the tests cover all {A.seeds}.</li>
        </ul>
        <Link href="/flywheel/detail/" className="cap-more">Every limit, in the detailed version <Icon name="arrow" size={14} /></Link></div>
      </section>

      <section>
        <p className="small muted">Source: <code>{F.source.replace("summary", "demo")}</code>, market {D.seed} of the run of commit <span className="mono">{D.commit}</span>.
          {" "}<Link href="/flywheel/detail/">The detailed version →</Link> <Link href="/notebook/flywheel/">The acceptance tests →</Link></p>
      </section>
    </>
  );
}
