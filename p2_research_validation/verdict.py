"""Verdict rules (Design 02 §5.5). Thresholds are pre-registered (ADR-0006): changing them
needs a new decision record, never a re-run after seeing a result."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .bias import FAIL, CheckResult

DSR_PASS = 0.95
DSR_REJECT = 0.80
PBO_PASS = 0.5
PBO_REJECT = 0.6

PASS, INCONCLUSIVE, REJECT = "PASS", "INCONCLUSIVE", "REJECT"


@dataclass(frozen=True)
class Verdict:
    verdict: str
    reasons: list[str] = field(default_factory=list)


def decide(
    checks: list[CheckResult],
    dsr: float | None = None,
    pbo: float | None = None,
    bss_low: float | None = None,
) -> Verdict:
    """Strategies are judged on DSR and PBO; binary signals on the lower end of the Brier
    skill interval (``bss_low``) instead of DSR. ``pbo=None`` means not assessed."""
    fails = [c for c in checks if c.status == FAIL]
    if fails:
        return Verdict(REJECT, [f"{c.name}: {c.reason}" for c in fails])

    reasons: list[str] = []
    reject = inconclusive = False
    # An undefined statistic (too few periods, T_eff <= 1 from heavy smoothing) is no evidence.
    for label, v in (("DSR", dsr), ("Brier skill lower bound", bss_low), ("PBO", pbo)):
        if v is not None and not math.isfinite(v):
            return Verdict(REJECT, [f"{label} undefined (too little effective data)"])
    if bss_low is not None:
        if bss_low > 0:
            reasons.append(f"Brier skill interval excludes zero (lower end {bss_low:.3f})")
        else:
            reject = True
            reasons.append(f"Brier skill interval includes zero (lower end {bss_low:.3f})")
    elif dsr is not None:
        if dsr < DSR_REJECT:
            reject = True
            reasons.append(f"DSR {dsr:.2f} < {DSR_REJECT}")
        elif dsr < DSR_PASS:
            inconclusive = True
            reasons.append(f"DSR {dsr:.2f} in [{DSR_REJECT}, {DSR_PASS})")
        else:
            reasons.append(f"DSR {dsr:.2f} >= {DSR_PASS}")
    if pbo is None:
        reasons.append("PBO not assessed")
    elif pbo >= PBO_REJECT:
        reject = True
        reasons.append(f"PBO {pbo:.2f} >= {PBO_REJECT}")
    elif pbo >= PBO_PASS:
        inconclusive = True
        reasons.append(f"PBO {pbo:.2f} in [{PBO_PASS}, {PBO_REJECT})")
    else:
        reasons.append(f"PBO {pbo:.2f} < {PBO_PASS}")

    if reject:
        return Verdict(REJECT, reasons)
    return Verdict(INCONCLUSIVE if inconclusive else PASS, reasons)
