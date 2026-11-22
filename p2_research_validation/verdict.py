"""Verdict rules (Design 02 §5.5). Thresholds are pre-registered (ADR-0006): changing them
needs a new decision record, never a re-run after seeing a result. The PBO rule follows
ADR-0007: a high PBO rejects only when the in-sample winner also fails out of sample. The
signal rule follows ADR-0033: a one-sided p-value for "no skill", not a bootstrap bound."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .bias import FAIL, CheckResult

DSR_PASS = 0.95
DSR_REJECT = 0.80
PBO_PASS = 0.5
PBO_REJECT = 0.6
# ADR-0033: one-sided level for "no skill"; the same condition as a two-sided 95% t-interval
# excluding zero.
SKILL_P_PASS = 0.025
# ADR-0007: with PBO >= PBO_REJECT, REJECT only if the in-sample winner is profitable out of
# sample in at most this share of splits (its out-of-sample Sharpe <= 0 in at least half).
WINNER_OOS_FAIL_SHARE = 0.5

PASS, INCONCLUSIVE, REJECT = "PASS", "INCONCLUSIVE", "REJECT"


@dataclass(frozen=True)
class Verdict:
    verdict: str
    reasons: list[str] = field(default_factory=list)


def decide(
    checks: list[CheckResult],
    dsr: float | None = None,
    pbo: float | None = None,
    skill_p: float | None = None,
    winner_oos_positive: float | None = None,
    caps: list[str] | None = None,
    bh_rejected: bool | None = None,
) -> Verdict:
    """Strategies are judged on DSR and PBO; binary signals on ``skill_p`` instead of DSR:
    the largest one-sided p-value for "no skill" over the time-block and issuer tests and both
    references (ADR-0033). ``pbo=None`` means not assessed.
    ``winner_oos_positive`` is the share of PBO splits in which the in-sample winner's
    out-of-sample Sharpe is > 0; when it is missing a high PBO rejects (the conservative side).
    ``caps``: reasons that limit the verdict to INCONCLUSIVE (ADR-0008: something p2 could not
    verify; ADR-0009: open family, project-wide DSR). ``bh_rejected``: for signals, whether
    Benjamini-Hochberg across the family rejects "no skill" for this trial; False caps the
    verdict."""
    if dsr is None and skill_p is None:
        raise ValueError("decide() needs dsr (strategies) or skill_p (signals)")
    fails = [c for c in checks if c.status == FAIL]
    if fails:
        return Verdict(REJECT, [f"{c.name}: {c.reason}" for c in fails])

    reasons: list[str] = []
    reject = inconclusive = False
    # An undefined statistic (too few periods, T_eff <= 1 from heavy smoothing) is no evidence.
    for label, v in (
        ("DSR", dsr),
        ("Brier skill p-value", skill_p),
        ("PBO", pbo),
        ("PBO winner out-of-sample share", winner_oos_positive),
    ):
        if v is not None and not math.isfinite(v):
            return Verdict(REJECT, [f"{label} undefined (too little effective data)"])
    if skill_p is not None:
        if skill_p <= SKILL_P_PASS:
            reasons.append(f"Brier skill p-value {skill_p:.4f} <= {SKILL_P_PASS}")
        else:
            reject = True
            reasons.append(f"Brier skill p-value {skill_p:.4f} > {SKILL_P_PASS}")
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
        if winner_oos_positive is None or winner_oos_positive <= WINNER_OOS_FAIL_SHARE:
            reject = True
            held = (
                ""
                if winner_oos_positive is None
                else (
                    f"; in-sample winner profitable out of sample in only {winner_oos_positive:.0%}"
                    " of splits"
                )
            )
            reasons.append(f"PBO {pbo:.2f} >= {PBO_REJECT}{held}")
        else:
            inconclusive = True
            reasons.append(
                f"PBO {pbo:.2f} >= {PBO_REJECT} but the in-sample winner is profitable out of "
                f"sample in {winner_oos_positive:.0%} of splits: selection added nothing, "
                "variants interchangeable (ADR-0007)"
            )
    elif pbo >= PBO_PASS:
        inconclusive = True
        reasons.append(f"PBO {pbo:.2f} in [{PBO_PASS}, {PBO_REJECT})")
    else:
        reasons.append(f"PBO {pbo:.2f} < {PBO_PASS}")

    if bh_rejected is False:
        inconclusive = True
        reasons.append("not significant after Benjamini-Hochberg across the family")
    for c in caps or []:
        inconclusive = True
        reasons.append(f"capped at INCONCLUSIVE: {c}")

    if reject:
        return Verdict(REJECT, reasons)
    return Verdict(INCONCLUSIVE if inconclusive else PASS, reasons)
