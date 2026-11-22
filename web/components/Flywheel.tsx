// A flywheel drawn as a ring: stages sit on a circle, arcs carry each stage's output to the next,
// and the last stage feeds the first. Positions are computed here (server-side) as percentages so
// the HTML text scales on its own; on phones CSS drops the ring and stacks the stages in order.
import { Icon, type IconName } from "./Icon";

export type FwStage = { icon: IconName; title: string; sub: string; k: string; href?: string };

const R_NODE = 38;   // ring radius, % of the box
const R_LABEL = 24;  // arc labels sit just inside the ring, clear of the stage cards

const pt = (deg: number, r: number) => {
  const a = (deg * Math.PI) / 180;
  return { x: 50 + r * Math.cos(a), y: 50 + r * Math.sin(a) };
};

export function Flywheel({ id, stages, arcs, hub, label, small = false }: {
  id: string; stages: FwStage[]; arcs: string[]; hub: React.ReactNode; label: string; small?: boolean;
}) {
  const n = stages.length, step = 360 / n, gap = small ? 21 : 19;
  const ang = (i: number) => -90 + i * step;
  const f = (v: number) => v.toFixed(2);
  return (
    <div className={`fw${small ? " fw-sm" : ""}`} role="group" aria-label={label}>
      <svg className="fw-ring" viewBox="0 0 100 100" aria-hidden="true">
        <defs>
          <marker id={`${id}-h`} viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto">
            <path d="M0 0L10 5L0 10z" fill="currentColor" />
          </marker>
        </defs>
        <circle className="fw-spin" cx="50" cy="50" r="46" />
        <circle className="fw-track" cx="50" cy="50" r={R_NODE} />
        {stages.map((_, i) => {
          const a = pt(ang(i) + gap, R_NODE), b = pt(ang(i + 1) - gap, R_NODE);
          return <path key={i} className="fw-arcl" d={`M${f(a.x)} ${f(a.y)}A${R_NODE} ${R_NODE} 0 0 1 ${f(b.x)} ${f(b.y)}`} markerEnd={`url(#${id}-h)`} />;
        })}
      </svg>
      <div className="fw-hub">{hub}</div>
      {stages.map((s, i) => {
        const p = pt(ang(i), R_NODE), q = pt(ang(i) + step / 2, R_LABEL);
        const body = (
          <>
            <span className="fw-ico"><Icon name={s.icon} size={small ? 16 : 18} /></span>
            <span className="fw-t"><b>{i + 1}. {s.title}</b><span>{s.sub}</span></span>
          </>
        );
        const style = { left: `${f(p.x)}%`, top: `${f(p.y)}%` };
        return [
          s.href
            ? <a key={`n${i}`} href={s.href} className={`fw-node k-${s.k}`} style={style}>{body}</a>
            : <div key={`n${i}`} className={`fw-node k-${s.k}`} style={style}>{body}</div>,
          <span key={`a${i}`} className="fw-arc" style={{ left: `${f(q.x)}%`, top: `${f(q.y)}%` }}>{arcs[i]}</span>,
        ];
      })}
      <span className="fw-back"><Icon name="refresh" size={14} />back to 1: the loop repeats</span>
    </div>
  );
}
