"""Entry points: judge a strategy or a signal against its registered trial (Design 02 §3).

Order matters and follows the validate skill: the trial must already be registered; bias
checks run first; statistics use the family's N from the ledger, not the caller's count.
"""

from __future__ import annotations

import hashlib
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
# Checks whose WARN caps the verdict at INCONCLUSIVE (ADR-0008 items 1 and 8, review 2).
STRATEGY_CAPPING = (
    "look-ahead (features)",
    "look-ahead (execution)",
    "survivorship",
    "delay canary",
    "implausible skill",
    "costs",
)
SIGNAL_CAPPING = ("look-ahead (features)", "label leakage (splits)", "out-of-fold predictions")


def _caps(
    checks: list[bias.CheckResult], capping: tuple[str, ...], waivers: dict[str, str]
) -> tuple[list[str], list[str]]:
    """(caps, waiver notes). A WARN on a capping check limits the verdict. A waiver lifts the
    cap only when the check lacked an input (``missing_input``) and the reason is not empty;
    a WARN that measured something is evidence and cannot be waived (review 2)."""
    for name, why in waivers.items():
        if not str(why).strip():
            raise ValueError(f"waiver for '{name}' needs a reason")
    caps, notes = [], []
    for c in checks:
        if c.status != bias.WARN or c.name not in capping:
            continue
        if c.name in waivers and c.missing_input:
            notes.append(f"waived by the caller: {c.name} ({waivers[c.name]})")
        else:
            caps.append(f"{c.name}: {c.reason}")
    return caps, notes


def _cap_open_family(caps: list[str], ledger: Ledger, family_id: str, n_trials: int) -> bool:
    """ADR-0009 item 3: a verdict on an open family is at most INCONCLUSIVE, because N may still
    grow. Appends the cap and returns True (provisional) if the family is open. ``is_stale`` in
    report.py tells later readers when N has grown since a report."""
    if ledger.family_closed(family_id):
        return False
    caps.append(f"family '{family_id}' is open (N = {n_trials} may grow); close it and re-evaluate")
    return True


def signal_inputs_hash(result: SignalResult) -> str:
    """Content hash of what a signal verdict rests on: predictions, labels and splits."""
    h = hashlib.sha256()
    for df in (result.predictions, result.labels):
        d = df.sort_values(["decision_at", "entity_id"]).reset_index(drop=True)
        h.update(pd.util.hash_pandas_object(d, index=False).to_numpy().tobytes())
    for tr, te in result.splits:
        h.update(np.asarray(tr, dtype=np.int64).tobytes() + b"|")
        h.update(np.asarray(te, dtype=np.int64).tobytes() + b";")
    return h.hexdigest()[:16]


@dataclass
class Evaluation:
    trial: dict
    verdict: Verdict
    checks: list[bias.CheckResult]
    metrics: dict
    family: list[dict] = field(default_factory=list)
    series: dict = field(default_factory=dict)


def _open_trial(ledger: Ledger, trial_id: str, digest: str) -> dict:
    """The trial being judged. A failed or abandoned trial cannot be revived; a completed one
    is judged only on the exact inputs (returns, or a signal's predictions, labels and
    splits) whose hash was stored when it completed."""
    trial = ledger.trial(trial_id)
    if trial["status"] in ("fail", "abandon"):
        raise ValueError(f"trial {trial_id} ended as '{trial['status']}' and cannot be evaluated")
    if trial["status"] == "complete":
        stored = ledger.stored_inputs_hash(trial_id)
        if stored != digest:
            raise ValueError(
                f"inputs for trial {trial_id} differ from those stored when it completed; "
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
    waivers: dict[str, str] | None = None,
) -> Evaluation:
    """``waivers``: {check name: reason} for capping checks whose input the caller knowingly
    cannot supply; each is printed in the verdict reasons and the report."""
    waivers = waivers or {}
    raw = result.returns.sort_index()
    r = raw.dropna()
    trial = _open_trial(ledger, trial_id, returns_hash(r))
    family_id = trial["family_id"]
    q = result.periods_per_year

    checks = [
        bias.check_return_gaps(raw),
        bias.check_look_ahead(result.features),
        bias.check_execution(result),
        bias.check_costs(result),
        bias.check_strategy_survivorship(result, reference_universe),
        bias.check_ic(result.features, result.asset_returns),
        bias.check_delay_canary(result),
    ]
    caps, waiver_notes = _caps(checks, STRATEGY_CAPPING, waivers)
    # Zero cost is what happened, not what the cost model dict says (review 2).
    paid = (result.gross_returns - result.returns).reindex(r.index).fillna(0.0)
    zero_cost = bool(paid.abs().sum() <= 1e-12)
    if zero_cost:
        caps.append("zero-cost backtest (gross equals net)")

    sr = st.sharpe(r)
    if trial["status"] != "complete":
        ledger.complete(trial_id, r, {"sharpe": sr, "sharpe_ann": st.annualize(sr, q), "T": len(r)})

    fam_ret = ledger.family_returns(family_id)
    fam_sharpes = [st.sharpe(fam_ret[c]) for c in fam_ret.columns]
    n_family = ledger.n_trials(family_id)
    n_project = ledger.n_trials()
    test = st.sharpe_test(r, n_family, fam_sharpes, max_lag=q)
    test_project = st.sharpe_test(r, n_project, fam_sharpes, max_lag=q)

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
    n_done = fam_ret.shape[1]
    ended_early = n_done < n_family
    if (
        not assessed
        and n_family >= st.MIN_TRIALS_FOR_PBO
        and (pbo_status != "low variety" or ended_early)
    ):
        # ADR-0008 item 6: ending trials early must not switch PBO off, including by leaving
        # only near-copies completed ("low variety", review 2).
        caps.append(
            f"PBO not assessed ({pbo_status}): {n_done} of {n_family} registered trials completed"
        )
    if test.dsr >= DSR_PASS > test_project.dsr:
        # ADR-0009 item 2: splitting trials into families must not lower N.
        caps.append(
            f"passes at family level only: DSR with project-wide N = {n_project} "
            f"is {test_project.dsr:.2f} < {DSR_PASS}"
        )
    provisional = _cap_open_family(caps, ledger, family_id, n_family)
    verdict = decide(checks, dsr=test.dsr, pbo=pbo_value, winner_oos_positive=winner_pos, caps=caps)
    verdict.reasons.extend(waiver_notes)

    gross = result.gross_returns.dropna()
    # From the weights when there are any, not the caller's number (review 3).
    traded = bias.weights_turnover(result.weights)
    turnover_ann = traded / len(r) * q if traded is not None else float(result.turnover.mean() * q)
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
        "family_closed": not provisional,
        "provisional": provisional,
        "zero_cost": zero_cost,
        "waivers": waivers,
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
        "turnover_ann": turnover_ann,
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


# The test behind a stored signal p-value. A completed trial stored under another value is
# rejudged on the same inputs before its p-value is used (ADR-0033).
SIGNAL_TEST = "adr0033-signflip-issuer-t"


def _horizon_periods(labels: pd.DataFrame) -> int:
    dates = np.sort(labels["decision_at"].unique())
    step = pd.Series(dates).diff().median()
    horizon = (labels["label_end"] - labels["label_start"]).median()
    return max(1, int(np.ceil(horizon / step))) if pd.notna(step) and step > pd.Timedelta(0) else 1


def _bh_for_trial(ledger: Ledger, family_id: str, trial_id: str) -> tuple[bool, float, int]:
    """Benjamini-Hochberg across every registered trial of the family (ADR-0008 item 2).
    Trials without a p-value yet (running, failed, abandoned) enter as p = 1, so an open
    family is judged conservatively; so does a completed trial whose stored p-value comes from
    an earlier signal test and has not been rejudged. Returns (rejected, adjusted p, m)."""
    fam = ledger.family(family_id)
    ids = [t.trial_id for t in fam]
    p = [
        t.metrics.get("p_value", 1.0)
        if t.status == "complete" and t.metrics.get("signal_test") == SIGNAL_TEST
        else 1.0
        for t in fam
    ]
    p = [1.0 if v is None else v for v in p]
    rejected, adjusted = st.benjamini_hochberg(p)
    k = ids.index(trial_id)
    return bool(rejected[k]), float(adjusted[k]), len(p)


def evaluate_signal(
    result: SignalResult,
    trial_id: str,
    ledger: Ledger,
    seed: int = 0,
    waivers: dict[str, str] | None = None,
) -> Evaluation:
    waivers = waivers or {}
    digest = signal_inputs_hash(result)
    trial = _open_trial(ledger, trial_id, digest)
    checks = [
        bias.check_look_ahead(result.features),
        *bias.check_label_leakage(result),
        bias.check_out_of_fold(result),
    ]
    caps, waiver_notes = _caps(checks, SIGNAL_CAPPING, waivers)

    keys = ["decision_at", "entity_id"]
    labels = result.labels.assign(ref_p2=st.past_base_rate(result.labels))
    df = result.predictions.merge(labels[[*keys, "label", "ref_p2"]], on=keys)
    df = df.reset_index(drop=True)
    block = _horizon_periods(result.labels)
    # Skill must hold against the caller's reference and against p2's past base rate. The
    # bootstrap intervals describe the skill; the verdict uses the p-value (ADR-0033).
    bss, draws = st.brier_skill_bootstrap(df, block=block, seed=seed)
    lo, hi = (float(x) for x in np.nanquantile(draws, [0.025, 0.975]))
    own = df.dropna(subset=["ref_p2"]).assign(ref=lambda d: d["ref_p2"])
    bss_p2, draws_p2 = st.brier_skill_bootstrap(own, block=block, seed=seed)
    lo_p2, hi_p2 = (float(x) for x in np.nanquantile(draws_p2, [0.025, 0.975]))
    # Two tests (time blocks, issuers) against two references; the weakest one decides.
    p_time, n_blocks = st.block_signflip_pvalue(df, block, seed=seed)
    p_issuer, n_issuers = st.cluster_t_pvalue(df)
    p_time_p2 = st.block_signflip_pvalue(own, block, seed=seed)[0]
    p_issuer_p2 = st.cluster_t_pvalue(own)[0]
    p_value = max(p_time, p_issuer, p_time_p2, p_issuer_p2)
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
        "bss_vs_past_base_rate": bss_p2,
        "bss_vs_past_base_rate_ci": [lo_p2, hi_p2],
        "p_value": p_value,
        "p_time": p_time,
        "p_issuer": p_issuer,
        "p_time_vs_past_base_rate": p_time_p2,
        "p_issuer_vs_past_base_rate": p_issuer_p2,
        "n_blocks": n_blocks,
        "n_issuers": n_issuers,
        "bootstrap_block_periods": block,
        "auc": st.auc(y, p),
        "event_rate": float(y.mean()),
        "n": len(df),
        "reference_model": result.reference_model,
    }
    family_id = trial["family_id"]
    if trial["status"] != "complete":
        ledger.complete(
            trial_id,
            None,
            {k: metrics[k] for k in ("bss", "auc", "n", "p_value")} | {"signal_test": SIGNAL_TEST},
            inputs_hash=digest,
        )
    else:
        # Same inputs (hash-checked above) under another test: record the new p-value so
        # the family is ranked on the current test. The old value stays in the log.
        stored = next(t for t in ledger.family(family_id) if t.trial_id == trial_id).metrics
        first = stored.get("p_value_before_rejudge")
        if stored.get("signal_test") != SIGNAL_TEST:
            first = stored.get("p_value") if first is None else first
            ledger.rejudge(
                trial_id,
                {"p_value": p_value, "p_value_before_rejudge": first, "signal_test": SIGNAL_TEST},
                f"judged again on the same inputs with the current signal test ({SIGNAL_TEST})",
            )
        if first is not None:
            metrics["p_value_before_rejudge"] = first
    bh, p_adj, m = _bh_for_trial(ledger, family_id, trial_id)
    metrics |= {
        "n_trials": m,
        "p_value_bh": p_adj,
        "waivers": waivers,
    }
    provisional = _cap_open_family(caps, ledger, family_id, m)
    verdict = decide(checks, skill_p=p_value, caps=caps, bh_rejected=bh)
    verdict.reasons.extend(waiver_notes)
    metrics |= {"family_closed": not provisional, "provisional": provisional}
    series = {
        "calibration": calib.reset_index().round(4).to_dict(orient="list"),
        "decile_event_rate": decile_rates.round(4).tolist(),
    }
    return Evaluation(
        trial, verdict, checks, metrics, _family_rows(ledger, trial["family_id"]), series
    )
