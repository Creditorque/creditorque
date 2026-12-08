// Product mark: an open ring that reads as a C (credit) and as a torque arrow turning a
// flywheel clockwise; the dot is the hub the loop turns around.
const RING = "M16 16.75A6.2 6.2 0 1 1 16 7.25";
const ARROW = "M18.7 9.5 17.5 5.4 14.4 9.1Z";

export function Mark({ size = 24 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" className="mark">
      <rect x="1" y="1" width="22" height="22" rx="6" fill="var(--ink)" />
      <path d={RING} fill="none" stroke="var(--bg)" strokeWidth="2.4" strokeLinecap="round" />
      <path d={ARROW} fill="var(--accent)" />
      <circle cx="12" cy="12" r="1.8" fill="var(--accent)" />
    </svg>
  );
}

// The name as a wordmark: "Credi" and "Torque" set apart by colour, not a space.
export function Wordmark() {
  return <span className="wordmark">Credi<span>Torque</span></span>;
}
