"""Demo cases 1-6 (Design 02 §8): four ways to fool yourself, one honest strategy, and a
calibration study of the referee itself.

Each case runs on its own ledger under ``data/ledger/demo/``: synthetic trials must never
count toward the project's real trial total, and cases must not count toward each other.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from . import stats as st
from . import synthetic as sy
from .contracts import SignalResult, StrategyResult
from .evaluate import Evaluation, evaluate_signal, evaluate_strategy
from .ledger import Ledger
from .verdict import DSR_PASS, decide

DEMO_LEDGER = Path("data/ledger/demo")
COST_BPS = 30.0
EXPECTED = {1: "REJECT", 2: "REJECT", 3: "REJECT", 4: "PASS", 5: "REJECT"}


@dataclass
class CaseResult:
    case: int
    name: str
    headline: str  # what a naive report would have claimed
    evaluation: Evaluation


def _ledger(case: int, seed: int) -> Ledger:
    root = DEMO_LEDGER / f"seed{seed}" / f"case{case}"
    shutil.rmtree(root, ignore_errors=True)
    return Ledger(root)


def _strategy(panel: sy.Panel, scores: pd.DataFrame, universe: pd.DataFrame, **q) -> StrategyResult:
    """Quintile portfolio from ``scores`` (decision_at, entity_id, score, feature_available_at)
    restricted to ``universe``."""
    keys = ["decision_at", "entity_id"]
    s = scores.merge(universe[keys], on=keys)
    w = sy.quintile_weights(s, **q)
    net, gross, turnover = sy.backtest(w, panel.returns, COST_BPS)
    return StrategyResult(
        returns=net,
        gross_returns=gross,
        turnover=turnover,
        weights=w,
        universe=universe[keys],
        features=s[[*keys, "feature_available_at", "score"]],
        periods_per_year=12,
        cost_model={"one_way_bps": COST_BPS},
        asset_returns=panel.returns,
    )


def _observed_quality(panel: sy.Panel) -> pd.DataFrame:
    q = panel.quality.rename(columns={"period_end": "decision_at", "x": "score"})
    return q.assign(feature_available_at=q["decision_at"])


def _ann(r: pd.Series) -> float:
    return st.annualize(st.sharpe(r), 12)


def case1_look_ahead(panel: sy.Panel, seed: int) -> CaseResult:
    """Score with next month's fundamentals; the timestamp honestly says when they arrived."""
    q = panel.quality.sort_values(["entity_id", "period_end"])
    nxt = q.groupby("entity_id")[["x", "period_end"]].shift(-1)
    scores = pd.DataFrame(
        {
            "decision_at": q["period_end"],
            "entity_id": q["entity_id"],
            "score": nxt["x"],
            "feature_available_at": nxt["period_end"],
        }
    ).dropna()
    res = _strategy(panel, scores, panel.universe)
    led = _ledger(1, seed)
    tid = led.register(
        "case1",
        "p2_demo",
        "Next month's fundamentals rank issuers",
        seed=seed,
        trial_id=f"s{seed}-case1",
    )
    led.close_family("case1")  # one pre-declared trial: N is final
    ev = evaluate_strategy(res, tid, led, panel.universe)
    return CaseResult(1, "Look-ahead", f"annualized Sharpe {_ann(res.returns):.2f}", ev)


def case2_survivorship(panel: sy.Panel, seed: int) -> CaseResult:
    """Buy the highest-yield (lowest-quality) quintile among issuers still alive at the end."""
    survivors = panel.universe[panel.universe["exit_at"].isna()]
    res = _strategy(panel, _observed_quality(panel), survivors, long_q=1, short_q=None)
    honest = _strategy(panel, _observed_quality(panel), panel.universe, long_q=1, short_q=None)
    led = _ledger(2, seed)
    tid = led.register(
        "case2",
        "p2_demo",
        "High-yield quintile earns its carry",
        seed=seed,
        trial_id=f"s{seed}-case2",
    )
    led.close_family("case2")  # one pre-declared trial: N is final
    ev = evaluate_strategy(res, tid, led, panel.universe)
    headline = (
        f"annualized Sharpe {_ann(res.returns):.2f} on survivors "
        f"(same rule on the point-in-time universe: {_ann(honest.returns):.2f})"
    )
    return CaseResult(2, "Survivorship", headline, ev)


def _default_labels(panel: sy.Panel, horizon: int = 12) -> pd.DataFrame:
    u = panel.universe.copy()
    end = u["decision_at"] + pd.offsets.MonthEnd(horizon)
    u = u[end <= panel.dates[-1]].copy()
    u["label_start"] = u["decision_at"]
    u["label_end"] = u["decision_at"] + pd.offsets.MonthEnd(horizon)
    u["label"] = ((u["exit_at"] > u["decision_at"]) & (u["exit_at"] <= u["label_end"])).astype(int)
    return u.reset_index(drop=True)


def case3_leakage(panel: sy.Panel, seed: int) -> CaseResult:
    """Predict default within 12 months with a nearest-neighbour model on (issuer, date),
    evaluated with shuffled 5-fold CV. Neighbouring months share most of their 12-month
    label window, so the training set holds near-copies of each test answer."""
    lab = _default_labels(panel)
    rng = np.random.default_rng(seed)
    fold = rng.integers(0, 5, len(lab))
    month = lab["decision_at"].rank(method="dense").astype(int).to_numpy() - 1
    ent = lab["entity_id"].astype("category").cat.codes.to_numpy()
    grid_y = np.full((ent.max() + 1, month.max() + 1), np.nan)
    grid_f = np.full_like(grid_y, -1)
    grid_y[ent, month] = lab["label"]
    grid_f[ent, month] = fold
    score = np.empty(len(lab))
    ref = np.empty(len(lab))
    splits = []
    for k in range(5):
        test = fold == k
        base = lab.loc[~test, "label"].mean()
        num = np.zeros(len(lab))
        den = np.zeros(len(lab))
        for off in (-3, -2, -1, 1, 2, 3):
            mm = month + off
            ok = (mm >= 0) & (mm < grid_y.shape[1])
            yv = np.where(ok, grid_y[ent, np.clip(mm, 0, grid_y.shape[1] - 1)], np.nan)
            fv = np.where(ok, grid_f[ent, np.clip(mm, 0, grid_y.shape[1] - 1)], -1)
            use = ~np.isnan(yv) & (fv != k) & (fv >= 0)
            num += np.where(use, yv, 0)
            den += use
        nn = np.where(den > 0, num / np.maximum(den, 1), base)
        score[test] = np.clip(nn[test], 0.001, 0.999)
        ref[test] = base
        splits.append((np.flatnonzero(~test), np.flatnonzero(test)))
    preds = lab[["decision_at", "entity_id"]].assign(score=score, ref=ref, fold=fold)
    feats = _observed_quality(panel).merge(lab[["decision_at", "entity_id"]])
    res = SignalResult(
        predictions=preds,
        labels=lab[["decision_at", "entity_id", "label", "label_start", "label_end"]],
        features=feats,
        task="binary",
        reference_model="overall default frequency in the training fold",
        splits=splits,
        label_horizon=pd.offsets.MonthEnd(12),
        embargo=pd.offsets.MonthEnd(12),
    )
    led = _ledger(3, seed)
    tid = led.register(
        "case3",
        "p2_demo",
        "Nearest neighbours predict default",
        seed=seed,
        trial_id=f"s{seed}-case3",
    )
    led.close_family("case3")  # one pre-declared trial: N is final
    ev = evaluate_signal(res, tid, led, seed=seed)
    return CaseResult(3, "Label leakage", f"AUC {ev.metrics['auc']:.2f}", ev)


LOOKBACKS = (1, 2, 3, 6, 9, 12, 18, 24)


def case4_clean(panel: sy.Panel, seed: int) -> CaseResult:
    """Eight pre-declared variants: trailing averages of observed quality over different
    lookbacks. The true signal is current quality, so variants capture it to different
    degrees. All eight are registered before any runs; the best is then judged."""
    q = _observed_quality(panel).sort_values(["entity_id", "decision_at"])
    led = _ledger(4, seed)
    ids = {
        lb: led.register(
            "case4",
            "p2_demo",
            f"Quality, {lb}-month average",
            {"lookback": lb},
            seed=seed,
            trial_id=f"s{seed}-case4-lb{lb:02d}",
        )
        for lb in LOOKBACKS
    }
    led.close_family("case4")  # all eight declared before any runs
    results = {}
    for lb, tid in ids.items():
        s = q.assign(
            score=q.groupby("entity_id")["score"].transform(
                lambda v, lb=lb: v.rolling(lb, 1).mean()
            )
        )
        res = _strategy(panel, s, panel.universe)
        led.complete(tid, res.returns, {"sharpe_ann": _ann(res.returns)})
        results[lb] = res
    best = max(results, key=lambda lb: st.sharpe(results[lb].returns))
    ev = evaluate_strategy(results[best], ids[best], led, panel.universe)
    return CaseResult(
        4,
        "Clean",
        f"best variant: {best}-month lookback, Sharpe {_ann(results[best].returns):.2f}",
        ev,
    )


def _bare_strategy(r: pd.Series) -> StrategyResult:
    empty = pd.DataFrame(columns=["decision_at", "entity_id"])
    return StrategyResult(r, r, pd.Series(0.0, index=r.index), empty, empty, pd.DataFrame())


def case5_selection(seed: int, n: int = 200, months: int = 60) -> CaseResult:
    """200 pure-noise strategies over five years; report the best."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2019-01-31", periods=months, freq="ME")
    led = _ledger(5, seed)
    series = {}
    for i in range(n):
        tid = led.register(
            "case5",
            "p2_demo",
            f"noise strategy {i}",
            {"i": i},
            seed=seed,
            trial_id=f"s{seed}-case5-{i:03d}",
        )
        r = pd.Series(rng.normal(0.0, 0.03, months), index=idx)
        led.complete(tid, r, {"sharpe_ann": _ann(r)})
        series[tid] = r
    led.close_family("case5")
    best = max(series, key=lambda t: st.sharpe(series[t]))
    ev = evaluate_strategy(_bare_strategy(series[best]), best, led)
    return CaseResult(
        5, "Selection", f"best of {n}: annualized Sharpe {_ann(series[best]):.2f}", ev
    )


# --- Case 6: calibration of the referee --------------------------------------------------


def _gaussian(rng, n, t, sr):
    return rng.standard_normal((n, t)) + sr


def _fat_tailed(rng, n, t, sr, df=5):
    """Student-t innovations, GARCH(1,1) volatility, and a regime shift halfway: the mean
    doubles in the second half and vanishes in the first, averaging to the target Sharpe."""
    z = rng.standard_t(df, (n, t)) / np.sqrt(df / (df - 2))
    var = np.ones(n)
    out = np.empty((n, t))
    a, b = 0.1, 0.85
    w = 1 - a - b
    for k in range(t):
        out[:, k] = np.sqrt(var) * z[:, k]
        var = w + a * out[:, k] ** 2 + b * var
    out /= out.std(axis=1, keepdims=True)
    mean = np.where(np.arange(t) < t // 2, 0.0, 2 * sr)
    return out + mean


def _smoothed(rng, n, t, sr, theta=0.8, lag=3):
    """Returns smoothed at lag 3 (r_t = e_t + 0.8 e_(t-3)): rho1 is 0, so a lag-1 correction
    misses it (ADR-0008 item 5). Rescaled to unit variance before adding the mean."""
    e = rng.standard_normal((n, t + lag))
    x = e[:, lag:] + theta * e[:, :-lag]
    return x / np.sqrt(1 + theta**2) + sr


def calibration(seed: int = 0, n: int = 500) -> dict:
    """Share of strategies judged PASS when each is the only trial (N = 1, PBO not assessed):
    the false positive rate at true Sharpe 0 and the power at true Sharpe > 0."""
    rng = np.random.default_rng(seed)
    out: dict = {"n_per_cell": n, "dsr_pass": DSR_PASS, "cells": []}
    for gen_name, gen in (
        ("gaussian", _gaussian),
        ("fat-tailed, GARCH, regime shift", _fat_tailed),
        ("smoothed at lag 3", _smoothed),
    ):
        for years in (5, 10, 20):
            t = 12 * years
            for sr_ann in (0.0, 0.3, 0.6, 1.0):
                x = gen(rng, n, t, sr_ann / np.sqrt(12))
                passed = np.mean([st.sharpe_test(row, 1).dsr >= DSR_PASS for row in x])
                out["cells"].append(
                    {
                        "generator": gen_name,
                        "years": years,
                        "true_sharpe_ann": sr_ann,
                        "pass_rate": float(passed),
                    }
                )
    return out


# --- Case 6b: calibration on whole families (ADR-0008 item 9, tests ADR-0007) ---------------

# Pre-registered before the first run (20261120): noise families PASS at most 7 % (else
# ADR-0007 is superseded); all-good families REJECTed at most 20 %; one-good-among-noise
# families PASS at least 50 %. The market-beta noise family is reported, not judged: a zero
# benchmark counts a market premium as skill, a known limit of the Sharpe-vs-zero test.
FAMILY_CRITERIA = {
    "noise": ("PASS", "<=", 0.07),
    "all good": ("REJECT", "<=", 0.20),
    "one good among noise": ("PASS", ">=", 0.50),
}


def _family(rng, kind: str, n: int, t: int) -> np.ndarray:
    """t x n monthly returns of one family (unit idiosyncratic volatility)."""
    noise = rng.standard_normal((t, n))
    if kind == "noise":
        return noise
    if kind == "all good":  # variants of one real signal: shared component, corr ~0.7
        common = rng.standard_normal((t, 1))
        x = np.sqrt(0.7) * common + np.sqrt(0.3) * noise
        return x + 0.8 / np.sqrt(12)
    if kind == "one good among noise":
        noise[:, 0] += 1.0 / np.sqrt(12)
        return noise
    if kind == "market-beta noise":  # zero alpha, exposure to a market with Sharpe 0.4
        market = rng.standard_normal((t, 1)) + 0.4 / np.sqrt(12)
        return (market + noise) / np.sqrt(2)
    raise ValueError(kind)


def family_calibration(seed: int = 0, n_families: int = 200, years: int = 20) -> dict:
    """Verdict shares when the full-sample best of a family is judged with the family's N,
    its Sharpe variance, PBO (S = 16) and the ADR-0007 winner condition. Bias checks are not
    part of this study (the families are synthetic and honest by construction)."""
    rng = np.random.default_rng(seed)
    t = 12 * years
    cells = []
    for kind in ("noise", "all good", "one good among noise", "market-beta noise"):
        for n in (5, 8):
            counts = {"PASS": 0, "INCONCLUSIVE": 0, "REJECT": 0}
            adr7_rescued = high_pbo = 0
            for _ in range(n_families):
                m = _family(rng, kind, n, t)
                srs = [st.sharpe(m[:, j]) for j in range(n)]
                best = int(np.argmax(srs))
                test = st.sharpe_test(m[:, best], n, srs)
                pbo = st.pbo_cscv(m, S=16)
                assessed = pbo.status == "assessed"
                win = float(np.mean(pbo.oos_sharpe > 0)) if assessed else None
                v = decide([], dsr=test.dsr, pbo=pbo.pbo, winner_oos_positive=win)
                counts[v.verdict] += 1
                if assessed and pbo.pbo >= 0.6:
                    high_pbo += 1
                    adr7_rescued += win > 0.5
            share = {k: c / n_families for k, c in counts.items()}
            crit = FAMILY_CRITERIA.get(kind)
            ok = None
            if crit:
                v, op, bound = crit
                ok = share[v] <= bound if op == "<=" else share[v] >= bound
            cells.append(
                {
                    "family": kind,
                    "n": n,
                    **{k.lower(): s for k, s in share.items()},
                    "high_pbo": high_pbo / n_families,
                    "adr7_rescued": adr7_rescued / n_families,
                    "criterion": f"{crit[0]} {crit[1]} {crit[2]:.0%}" if crit else "report only",
                    "met": ok,
                }
            )
    return {"n_families": n_families, "years": years, "cells": cells}


def run_cases(seed: int) -> list[CaseResult]:
    panel = sy.make_panel(seed=seed)
    return [
        case1_look_ahead(panel, seed),
        case2_survivorship(panel, seed),
        case3_leakage(panel, seed),
        case4_clean(panel, seed),
        case5_selection(seed),
    ]
