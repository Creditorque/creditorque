"""Bias checks (Design 02 §5.4). Each returns a CheckResult: PASS, WARN or FAIL with a reason."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .contracts import SignalResult, StrategyResult
from .splits import check_splits

PASS, WARN, FAIL = "PASS", "WARN", "FAIL"
SURVIVORSHIP_TOLERANCE = 0.01
IMPLAUSIBLE_IC = 0.3
# Delay canary (ADR-0008 item 8): one extra period of delay keeping less than this share of
# the Sharpe ratio means the edge lives in the first period after the decision, where leaks live.
CANARY_KEEP = 0.4


@dataclass(frozen=True)
class CheckResult:
    name: str
    status: str
    reason: str
    n_offending: int = 0
    # True when the check could not run for lack of an input. Only such WARNs can be waived;
    # a WARN that measured something (a decay, an implausible IC) is evidence (review 2).
    missing_input: bool = False


def _missing(name: str, reason: str) -> CheckResult:
    return CheckResult(name, WARN, reason, 0, True)


def check_look_ahead(features: pd.DataFrame) -> CheckResult:
    """FAIL if any feature row became available after its decision time, or has no
    availability time at all (unknown availability cannot be shown to be point in time)."""
    name = "look-ahead (features)"
    if features is None or features.empty:
        return _missing(name, "no feature panel supplied; not checked")
    missing = features["feature_available_at"].isna() | features["decision_at"].isna()
    if missing.any():
        n = int(missing.sum())
        return CheckResult(name, FAIL, f"{n} feature rows have no availability or decision time", n)
    bad = features["feature_available_at"] > features["decision_at"]
    n = int(bad.sum())
    if n:
        lag = (
            features.loc[bad, "feature_available_at"] - features.loc[bad, "decision_at"]
        ).median()
        return CheckResult(
            name, FAIL, f"{n} feature rows available after decision (median {lag})", n
        )
    return CheckResult(name, PASS, f"all {len(features)} feature rows available at decision time")


def _portfolio_returns(weights: pd.DataFrame, asset_returns: pd.DataFrame, lag: int) -> pd.Series:
    """Gross return per period when weights decided at ``decision_at`` earn:
    lag 1 -> the first period ending after the decision (honest: fill at the next close);
    lag 0 -> the period ending at the decision (its return was already known)."""
    periods = np.sort(asset_returns["period_end"].unique())
    d = weights["decision_at"].to_numpy()
    side = "right" if lag else "left"
    i = np.searchsorted(periods, d, side=side) + max(lag - 1, 0)
    ok = i < len(periods)
    if not lag:
        ok &= periods[np.minimum(i, len(periods) - 1)] == d
    w = weights[ok].assign(period_end=periods[i[ok]])
    m = w.merge(asset_returns, on=["period_end", "entity_id"], how="left")
    m["ret"] = m["ret"].fillna(0.0)
    return (m["weight"] * m["ret"]).groupby(m["period_end"]).sum()


def check_execution(result: StrategyResult, tol: float = 1e-8) -> CheckResult:
    """Re-derive gross returns from the weights. Weights decided at period end k may only
    earn period k + 1 (fill at the next close). FAIL if the reported returns match weights
    earning the period they were decided in."""
    name = "look-ahead (execution)"
    if result.asset_returns is None:
        return _missing(name, "no per-entity returns supplied; execution lag not checked")
    gross = result.gross_returns.dropna()
    lagged = _portfolio_returns(result.weights, result.asset_returns, 1).reindex(gross.index)
    same = _portfolio_returns(result.weights, result.asset_returns, 0).reindex(gross.index)
    err_lag = float((gross - lagged.fillna(0)).abs().max())
    err_same = float((gross - same.fillna(0)).abs().max())
    if err_lag <= tol:
        return CheckResult(name, PASS, "gross returns reproduce with a one-period execution lag")
    if err_same <= tol:
        return CheckResult(
            name, FAIL, "returns earned in the same period the weights were decided", len(gross)
        )
    return CheckResult(
        name, WARN, f"gross returns not reproducible from weights (max gap {err_lag:.2e})"
    )


def traded_universe(result: StrategyResult) -> pd.DataFrame | None:
    """The (decision_at, entity_id) pairs the strategy actually scored: its feature panel.
    None without one: the declared universe alone is a claim, not evidence (review 2)."""
    keys = ["decision_at", "entity_id"]
    if result.features is not None and not result.features.empty:
        return result.features[keys].drop_duplicates()
    return None


def check_strategy_survivorship(
    result: StrategyResult, reference: pd.DataFrame | None
) -> CheckResult:
    scored = traded_universe(result)
    if scored is None:
        return _missing("survivorship", "no feature panel: the scored entities are unknown")
    return check_survivorship(scored, reference)


def check_delay_canary(result: StrategyResult) -> CheckResult:
    """Re-derive gross returns with every trade filled one period later than honest execution.
    A genuine signal on slow-moving information keeps most of its Sharpe; an edge that comes
    from information leaking into the first period (look-ahead hidden behind honest-looking
    timestamps) mostly vanishes. Needs no caller timestamps."""
    name = "delay canary"
    if result.asset_returns is None or result.weights is None or result.weights.empty:
        return _missing(name, "no weights or per-entity returns; not checked")
    on_time = _portfolio_returns(result.weights, result.asset_returns, 1)
    late = _portfolio_returns(result.weights, result.asset_returns, 2)
    sr_on, sr_late = on_time.mean() / on_time.std(), late.mean() / late.std()
    if not np.isfinite(sr_on) or sr_on <= 0:
        return CheckResult(name, PASS, f"no positive edge to test (Sharpe {sr_on:.2f})")
    keep = sr_late / sr_on
    msg = f"one period of extra delay keeps {keep:.0%} of the per-period Sharpe"
    if keep < CANARY_KEEP:
        return CheckResult(name, WARN, msg + "; edge sits in the first period, check for leaks", 1)
    return CheckResult(name, PASS, msg)


def check_survivorship(universe: pd.DataFrame, reference: pd.DataFrame | None) -> CheckResult:
    """Compare the strategy's universe with the point-in-time reference.

    ``reference``: decision_at, entity_id, exit_at (NaT if never exited). FAIL if more than
    1 % of reference (decision, entity) pairs that later exited are missing from the strategy.
    Without a reference: WARN if a sample over 3 years shows no entity ever leaving.
    """
    name = "survivorship"
    if universe is None or universe.empty:
        return _missing(name, "no universe supplied; not checked")
    if reference is None:
        dates = np.sort(universe["decision_at"].unique())
        span = pd.Timestamp(dates[-1]) - pd.Timestamp(dates[0])
        last = set(universe.loc[universe["decision_at"] == dates[-1], "entity_id"])
        ever_left = set(universe["entity_id"]) - last
        if span > pd.Timedelta(days=3 * 365) and not ever_left:
            return CheckResult(
                name, WARN, "no reference universe, and no entity ever leaves the sample"
            )
        return _missing(name, "no reference universe supplied; not checked")
    ref = reference[reference["exit_at"].notna()]
    if ref.empty:
        return CheckResult(name, PASS, "no exits in the reference universe")
    have = set(zip(universe["decision_at"], universe["entity_id"], strict=True))
    missing = [k for k in zip(ref["decision_at"], ref["entity_id"], strict=True) if k not in have]
    share = len(missing) / len(ref)
    msg = f"{share:.1%} of eligible-then-exited entity-dates missing from the strategy universe"
    if share > SURVIVORSHIP_TOLERANCE:
        return CheckResult(name, FAIL, msg, len(missing))
    return CheckResult(name, PASS, msg, len(missing))


def check_label_leakage(result: SignalResult) -> list[CheckResult]:
    """Splits: re-derive overlaps from the indices actually used. Timing: label before decision."""
    labels = result.labels
    out = []
    early = int((labels["label_start"] < labels["decision_at"]).sum())
    out.append(
        CheckResult(
            "label leakage (timing)", FAIL, f"{early} labels start before their decision", early
        )
        if early
        else CheckResult(
            "label leakage (timing)", PASS, "every label starts at or after its decision"
        )
    )
    if not result.splits:
        out.append(_missing("label leakage (splits)", "no splits supplied; not checked"))
        return out
    # The audit embargo is the largest of the caller's embargo, the caller's horizon and the
    # longest label in the data, so the caller cannot shrink it (review 2).
    data_h = (labels["label_end"] - labels["label_start"]).max()
    ref = labels["decision_at"].max()
    candidates = [data_h] + [
        (ref + x) - ref for x in (result.embargo, result.label_horizon) if x is not None
    ]
    embargo = max(candidates)
    rep = check_splits(labels, result.splits, embargo)
    if rep.leaked:
        out.append(
            CheckResult(
                "label leakage (splits)",
                FAIL,
                f"{rep.n_overlap} training rows overlap the test labels and {rep.n_embargo} sit in "
                f"the embargo, in {len(rep.folds_with_leak)} of {rep.n_folds} folds",
                rep.n_overlap + rep.n_embargo,
            )
        )
    else:
        out.append(
            CheckResult("label leakage (splits)", PASS, f"no overlap in {rep.n_folds} folds")
        )
    return out


def check_ic(features: pd.DataFrame, asset_returns: pd.DataFrame | None) -> CheckResult:
    """WARN if any single feature's mean cross-sectional rank IC with next-period return
    exceeds 0.3 in absolute value: far above published single-factor ICs, so more likely a leak."""
    name = "implausible skill"
    if asset_returns is None or features is None or features.empty:
        return _missing(name, "no per-entity returns; not checked")
    periods = np.sort(asset_returns["period_end"].unique())
    nxt = dict(zip(periods[:-1], periods[1:], strict=True))
    f = features.assign(period_end=features["decision_at"].map(nxt)).dropna(subset=["period_end"])
    m = f.merge(asset_returns, on=["period_end", "entity_id"])
    cols = [
        c for c in features.columns if c not in ("decision_at", "entity_id", "feature_available_at")
    ]
    worst, worst_col = 0.0, None
    for c in cols:
        if not pd.api.types.is_numeric_dtype(m[c]):
            continue
        ic = m.groupby("decision_at").apply(
            lambda g, c=c: g[c].rank().corr(g["ret"].rank()), include_groups=False
        )
        v = float(ic.mean())
        if abs(v) > abs(worst):
            worst, worst_col = v, c
    if abs(worst) > IMPLAUSIBLE_IC:
        return CheckResult(name, WARN, f"feature '{worst_col}' has mean rank IC {worst:.2f}", 1)
    return CheckResult(name, PASS, f"largest mean rank IC {worst:.2f}")


def check_out_of_fold(result: SignalResult) -> CheckResult:
    """Every prediction must come from the test set of the split named in its ``fold`` column,
    and each labelled row may be tested at most once. Otherwise clean splits prove nothing
    about the predictions."""
    name = "out-of-fold predictions"
    if not result.splits:
        return _missing(name, "no splits supplied; not checked")
    keys = ["decision_at", "entity_id"]
    pos = result.labels[keys].reset_index(drop=True).reset_index(names="pos")
    pred = result.predictions.merge(pos, on=keys, how="left")
    unmatched = int(pred["pos"].isna().sum())
    owner = np.full(len(pos), -1)
    times = np.zeros(len(pos), dtype=int)
    for k, (_, test_idx) in enumerate(result.splits):
        idx = np.asarray(test_idx)
        owner[idx] = k
        times[idx] += 1
    p = pred["pos"].dropna().astype(int).to_numpy()
    fold = pred.loc[pred["pos"].notna(), "fold"].to_numpy()
    wrong = int((owner[p] != fold).sum())
    multi = int((times[p] > 1).sum())
    # Coverage (review 2): every tested row has exactly one prediction, so rows cannot be
    # dropped after seeing how they scored.
    counts = np.bincount(p, minlength=len(pos))
    tested = times > 0
    uncovered = int((tested & (counts == 0)).sum())
    duplicated = int((counts > 1).sum())
    n = unmatched + wrong + multi + uncovered + duplicated
    if n:
        return CheckResult(
            name,
            FAIL,
            f"{wrong} predictions not in their fold's test set, {multi} rows tested more than "
            f"once, {unmatched} without a label row, {uncovered} tested rows without a "
            f"prediction, {duplicated} rows predicted more than once",
            n,
        )
    return CheckResult(name, PASS, f"all {len(pred)} predictions come from their fold's test set")


def check_return_gaps(returns: pd.Series) -> CheckResult:
    """FAIL on a missing value inside the series span: dropping periods (say, the losing
    ones) changes the Sharpe ratio while looking like a data gap (review 2)."""
    name = "return gaps"
    r = returns.sort_index()
    valid = r.notna().to_numpy()
    if not valid.any():
        return CheckResult(name, FAIL, "no returns", len(r))
    first, last = np.argmax(valid), len(valid) - 1 - np.argmax(valid[::-1])
    gaps = int((~valid[first : last + 1]).sum())
    if gaps:
        return CheckResult(name, FAIL, f"{gaps} missing periods inside the return series", gaps)
    return CheckResult(name, PASS, f"{last - first + 1} consecutive periods, none missing")


def weights_turnover(weights: pd.DataFrame) -> float | None:
    """Total one-way turnover implied by the weights: half the summed absolute weight changes
    between decisions (entering from cash at the first decision is not counted)."""
    if weights is None or weights.empty:
        return None
    wide = weights.pivot_table(
        index="decision_at", columns="entity_id", values="weight", fill_value=0.0
    ).sort_index()
    return float(wide.diff().abs().sum(axis=1).sum() / 2)


def check_costs(result: StrategyResult, tol: float = 1e-8) -> CheckResult:
    """Net returns must not exceed gross in any period, and gross minus net must equal the
    cost the cost model implies for the reported turnover. The verdict is computed on net
    returns, which nothing else ties to the weights (review 2)."""
    name = "costs"
    net, gross = result.returns.sort_index(), result.gross_returns.sort_index()
    gap = (gross - net).reindex(net.index)
    if (gap < -tol).any():
        n = int((gap < -tol).sum())
        return CheckResult(name, FAIL, f"net return above gross in {n} periods", n)
    bps = result.cost_model.get("one_way_bps") if result.cost_model else None
    if bps is None:
        return _missing(name, "cost model has no 'one_way_bps'; costs not re-derived")
    # Turnover is the caller's number too: tie it to the weights (review 3). Totals are
    # compared, so the convention for which period a trade is booked in does not matter.
    derived = weights_turnover(result.weights)
    if derived is not None and float(result.turnover.sum()) < 0.99 * derived:
        return CheckResult(
            name,
            WARN,
            f"reported turnover {float(result.turnover.sum()):.2f} is below the "
            f"{derived:.2f} implied by the weights",
            1,
        )
    # One-way turnover is half the traded notional; each traded unit pays one_way_bps.
    implied = (2 * result.turnover * bps / 1e4).reindex(net.index).fillna(0.0)
    err = float((gap.fillna(0.0) - implied).abs().max())
    if err > max(tol, 1e-6):
        return CheckResult(
            name, WARN, f"gross − net differs from turnover × cost model by up to {err:.2e}", 1
        )
    return CheckResult(name, PASS, f"net = gross − turnover × {bps} bps one way")
