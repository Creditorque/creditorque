"""Entry points: judge a strategy or a signal against its registered trial (Design 02 §3).

Order matters and follows the validate skill: the trial must already be registered; bias
checks run first; statistics use the family's N from the ledger, not the caller's count.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import bias
from . import stats as st
from .contracts import SignalResult, StrategyResult
from .ledger import Ledger, returns_hash
from .verdict import DSR_PASS, Verdict, decide

PBO_S = 16
PBO_SENSITIVITY = (8, 24)


@dataclass
class Evaluation:
    trial: dict
    verdict: Verdict
    checks: list[bias.CheckResult]
    metrics: dict
    family: list[dict] = field(default_factory=list)
    series: dict = field(default_factory=dict)


def _open_trial(ledger: Ledger, trial_id: str, returns: pd.Series | None) -> dict:
    """The trial being judged. A failed or abandoned trial cannot be revived; a completed one
    is judged only on the exact series stored when it completed."""
    trial = ledger.trial(trial_id)
    if trial["status"] in ("fail", "abandon"):
        raise ValueError(f"trial {trial_id} ended as '{trial['status']}' and cannot be evaluated")
    if trial["status"] == "complete" and returns is not None:
        stored = ledger.stored_returns_hash(trial_id)
        if stored != returns_hash(returns):
            raise ValueError(
                f"returns for trial {trial_id} differ from those stored when it completed; "
                "register a new trial instead"
            )
    return trial


def _pbo(matrix: pd.DataFrame, S: int) -> st.PBOResult | None:
    m = matrix.sort_index().dropna().to_numpy()
    if m.shape[0] < 2 * S:
        return None
    return st.pbo_cscv(m, S=S)


def _family_rows(ledger: Ledger, family_id: str) -> list[dict]:
    rows = []
    for t in ledger.family(family_id):
        rows.append(
            {"trial_id": t.trial_id, "status": t.status, "sharpe_ann": t.metrics.get("sharpe_ann")}
        )
    return rows


def evaluate_strategy(
    result: StrategyResult,
    trial_id: str,
    ledger: Ledger,
    reference_universe: pd.DataFrame | None = None,
) -> Evaluation:
    raw = result.returns.sort_index()
    r = raw.dropna()
    trial = _open_trial(ledger, trial_id, r)
    family_id = trial["family_id"]
    q = result.periods_per_year

    checks = [
        bias.check_look_ahead(result.features),
        bias.check_execution(result),
        bias.check_survivorship(bias.traded_universe(result), reference_universe),
        bias.check_ic(result.features, result.asset_returns),
    ]

    sr = st.sharpe(r)
    if trial["status"] != "complete":
        ledger.complete(trial_id, r, {"sharpe": sr, "sharpe_ann": st.annualize(sr, q), "T": len(r)})

    fam_ret = ledger.family_returns(family_id)
    fam_sharpes = [st.sharpe(fam_ret[c]) for c in fam_ret.columns]
    n_family = ledger.n_trials(family_id)
    n_project = ledger.n_trials()
    test = st.sharpe_test(r, n_family, fam_sharpes)
    test_project = st.sharpe_test(r, n_project, fam_sharpes)

    pbo = _pbo(fam_ret, PBO_S) if fam_ret.shape[1] >= st.MIN_TRIALS_FOR_PBO else None
    if pbo is None and fam_ret.shape[1] >= st.MIN_TRIALS_FOR_PBO:
        pbo_status = "too few periods"
    else:
        pbo_status = pbo.status if pbo else "too few trials"
    pbo_value = pbo.pbo if pbo else None
    sens = {}
    if pbo is not None and pbo.status == "assessed":
        for s in PBO_SENSITIVITY:
            alt = _pbo(fam_ret, s)
            sens[s] = alt.pbo if alt else None

    assessed = pbo is not None and pbo.status == "assessed"
    winner_pos = float(np.mean(pbo.oos_sharpe > 0)) if assessed else None
    verdict = decide(checks, dsr=test.dsr, pbo=pbo_value, winner_oos_positive=winner_pos)
    if verdict.verdict == "PASS" and test_project.dsr < DSR_PASS:
        verdict.reasons.append(
            "passes at family level only: DSR with project-wide "
            f"N = {n_project} is {test_project.dsr:.2f}"
        )

    gross = result.gross_returns.dropna()
    metrics = {
        "sharpe_per_period": test.sharpe,
        "sharpe_ann": st.annualize(test.sharpe, q, r),  # Lo (2002) eta(q), for display
        "sharpe_ann_sqrt_q": st.annualize(test.sharpe, q),
        "gross_sharpe_ann": st.annualize(st.sharpe(gross), q),
        "T": test.t,
        "T_nan_dropped": int(raw.isna().sum()),
        "pbo_matrix_rows": int(fam_ret.dropna().shape[0]),
        "pbo_matrix_rows_unaligned": int(fam_ret.shape[0] - fam_ret.dropna().shape[0]),
        "T_eff": test.t_eff,
        "rho1": test.rho1,
        "skew": test.skew,
        "kurtosis": test.kurt,
        "psr0": test.psr0,
        "sr0": test.sr0,
        "dsr": test.dsr,
        "dsr_project": test_project.dsr,
        "n_trials": n_family,
        "n_trials_project": n_project,
        "var_sr": test.var_sr,
        "var_sr_source": test.var_sr_source,
        "pbo": pbo_value,
        "pbo_status": pbo_status,
        "pbo_S": PBO_S,
        "pbo_sensitivity": sens,
        "pbo_dropped_rows": pbo.dropped_rows if pbo else None,
        "pbo_median_corr": pbo.median_corr if pbo else None,
        "degradation_slope": pbo.degradation_slope if pbo and pbo.status == "assessed" else None,
        "turnover_ann": float(result.turnover.mean() * q) if len(result.turnover) else None,
        "cost_model": result.cost_model,
    }
    equity = (1 + r).cumprod()
    series = {
        "dates": [d.isoformat() for d in r.index],
        "equity_curve": equity.round(6).tolist(),
        "drawdown": (equity / equity.cummax() - 1).round(6).tolist(),
    }
    if pbo is not None and pbo.status == "assessed":
        counts, edges = np.histogram(pbo.logits, bins=20)
        series["pbo_logit_hist"] = {"counts": counts.tolist(), "edges": np.round(edges, 4).tolist()}
        series["pbo_winner_oos_positive"] = winner_pos
    return Evaluation(trial, verdict, checks, metrics, _family_rows(ledger, family_id), series)


def _horizon_periods(labels: pd.DataFrame) -> int:
    dates = np.sort(labels["decision_at"].unique())
    step = pd.Series(dates).diff().median()
    horizon = (labels["label_end"] - labels["label_start"]).median()
    return max(1, int(np.ceil(horizon / step))) if pd.notna(step) and step > pd.Timedelta(0) else 1


def evaluate_signal(
    result: SignalResult, trial_id: str, ledger: Ledger, seed: int = 0
) -> Evaluation:
    trial = _open_trial(ledger, trial_id, None)
    checks = [
        bias.check_look_ahead(result.features),
        *bias.check_label_leakage(result),
        bias.check_out_of_fold(result),
    ]

    keys = ["decision_at", "entity_id"]
    df = result.predictions.merge(result.labels[[*keys, "label"]], on=keys).reset_index(drop=True)
    block = _horizon_periods(result.labels)
    bss, lo, hi = st.brier_skill_interval(df, block=block, seed=seed)
    y, p = df["label"].to_numpy(float), df["score"].to_numpy(float)

    bins = np.clip((p * 10).astype(int), 0, 9)
    calib = (
        pd.DataFrame({"bin": bins, "p": p, "y": y})
        .groupby("bin")
        .agg(mean_pred=("p", "mean"), event_rate=("y", "mean"), n=("y", "size"))
    )
    dec = pd.qcut(pd.Series(p).rank(method="first"), 10, labels=False)
    decile_rates = pd.Series(y).groupby(dec).mean()

    metrics = {
        "brier": st.brier(y, p),
        "brier_ref": st.brier(y, df["ref"]),
        "bss": bss,
        "bss_ci": [lo, hi],
        "bootstrap_block_periods": block,
        "auc": st.auc(y, p),
        "event_rate": float(y.mean()),
        "n": len(df),
        "reference_model": result.reference_model,
        "n_trials": ledger.n_trials(trial["family_id"]),
    }
    if trial["status"] != "complete":
        ledger.complete(trial_id, None, {k: metrics[k] for k in ("bss", "auc", "n")})
    verdict = decide(checks, bss_low=lo)
    series = {
        "calibration": calib.reset_index().round(4).to_dict(orient="list"),
        "decile_event_rate": decile_rates.round(4).tolist(),
    }
    return Evaluation(
        trial, verdict, checks, metrics, _family_rows(ledger, trial["family_id"]), series
    )
