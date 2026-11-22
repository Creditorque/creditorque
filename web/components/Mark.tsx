// Original product mark: three rising bars (evidence) under a check line (the evaluation).
export function Mark({ size = 22 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" className="mark">
      <rect x="1" y="1" width="22" height="22" rx="6" fill="var(--ink)" />
      <rect x="6" y="13" width="3" height="5" rx="1" fill="var(--bg)" />
      <rect x="10.5" y="10" width="3" height="8" rx="1" fill="var(--bg)" />
      <rect x="15" y="7" width="3" height="11" rx="1" fill="var(--accent)" />
    </svg>
  );
}
