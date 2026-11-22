"""p5 minimum run (ADR-0031): expression language, gate periods, one run with faked LLM calls."""

import hashlib
import json

import numpy as np
import pandas as pd
import pytest

from common.llm import Result
from p2_research_validation.ledger import Ledger
from p5_autonomous_research import gate, run
from p5_autonomous_research.language import ExpressionError, evaluate, parse

DATES = pd.date_range("2010-01-31", periods=60, freq="ME", tz="UTC") + pd.Timedelta(hours=21)


def _panel(n=60, seed=0):
    rng = np.random.default_rng(seed)
    rows = [
        {"decision_at": d, "cik": c, "sector": "A" if c < n // 2 else "B",
         **{f: rng.normal() for f in run.FIELDS}, "feature_available_at": d - pd.Timedelta(days=1)}
        for d in DATES for c in range(n)
    ]  # fmt: skip
    feats = pd.DataFrame(rows)
    rets = feats[["decision_at", "cik"]].rename(columns={"decision_at": "period_end"})
    rets = rets.assign(ret=rng.normal(0, 0.02, len(rets)))
    return feats, rets


# ---- language ----


@pytest.mark.parametrize(
    "expr",
    [
        "-leverage",
        "delta(rel_spread, 3) / (1 + abs(coverage))",
        "rank(fcf_debt) - 0.5",
        "zscore_sector(log1p(duration)) + lag(ig_share, 12)",
    ],  # fmt: skip
)
def test_valid_expressions_parse(expr):
    parse(expr)


@pytest.mark.parametrize(
    "expr",
    [
        "returns",
        "lag(leverage, -1)",
        "lag(leverage, 0)",
        "lag(leverage, 13)",
        "lag(leverage, 1.5)",
        "lag(leverage, k)",
        "leverage ** 2",
        "__import__('os')",
        "leverage.real",
        "f(leverage)",
        "rank(leverage, 2)",
        "lag(x=leverage, k=1)",
        "'leverage'",
        "True",
        "leverage if 1 else 0",
        "leverage +",
    ],  # fmt: skip
)
def test_anything_outside_the_grammar_is_rejected(expr):
    with pytest.raises(ExpressionError):
        parse(expr)


def test_evaluation_matches_hand_computation():
    feats, _ = _panel(n=4)
    v = evaluate(parse("delta(leverage, 2) * 2 + lag(coverage, 1)"), feats).set_axis(
        pd.MultiIndex.from_frame(feats[["decision_at", "cik"]])
    )
    lev = feats.pivot(index="decision_at", columns="cik", values="leverage")
    cov = feats.pivot(index="decision_at", columns="cik", values="coverage")
    d, c = DATES[5], 3
    assert v[(d, c)] == pytest.approx(
        2 * (lev.loc[d, c] - lev.loc[DATES[3], c]) + cov.loc[DATES[4], c]
    )
    assert np.isnan(v[(DATES[1], c)])  # not enough history for a 2-month delta


def test_lag_never_reads_the_future():
    feats, _ = _panel(n=4)
    base = evaluate(parse("lag(leverage, 1) + rank(coverage)"), feats)
    later = feats["decision_at"] > DATES[30]
    changed = feats.assign(leverage=feats["leverage"].where(~later, 99.0))
    v = evaluate(parse("lag(leverage, 1) + rank(coverage)"), changed)
    early = feats["decision_at"] <= DATES[30]
    pd.testing.assert_series_equal(base[early], v[early])


def test_zscore_sector_is_zero_mean_within_each_date_and_sector():
    feats, _ = _panel(n=40)  # 20 names per sector, above p1's MIN_SECTOR
    z = evaluate(parse("zscore_sector(leverage)"), feats)
    m = feats.assign(z=z).groupby(["decision_at", "sector"])["z"].agg(["mean", "std"])
    assert np.allclose(m["mean"], 0) and np.allclose(m["std"], 1)


def test_a_gap_in_the_grid_is_refused():
    feats, _ = _panel(n=2)
    with pytest.raises(ValueError):
        evaluate(parse("lag(leverage, 1)"), feats[feats["decision_at"] != DATES[10]])


# ---- gate ----


def test_division_by_zero_is_missing_before_it_is_ranked():
    feats, _ = _panel(n=4)
    feats.loc[0, "coverage"] = 0.0
    v = evaluate(parse("rank(1 / coverage)"), feats)
    assert np.isnan(v[0]) and v.drop(0).notna().all()


def test_small_sectors_are_pooled_into_other_for_zscores():
    feats, _ = _panel(n=40)
    feats["sector"] = np.where(feats["cik"] < 35, "A", np.where(feats["cik"] < 38, "B", "C"))
    z = evaluate(parse("zscore_sector(leverage)"), feats)
    small = feats.assign(z=z)[feats["cik"] >= 35].groupby("decision_at")["z"]
    big = feats.assign(z=z)[feats["cik"] < 35].groupby("decision_at")["z"]
    assert np.allclose(big.mean(), 0)  # B and C (3 and 2 names) are one "Other" group of 5
    assert np.allclose(small.mean(), 0) and np.allclose(small.std(), 1)


# ---- gate ----


def test_holdout_is_the_last_36_and_discovery_starts_after_the_longest_lag():
    p = gate.Periods(pd.DatetimeIndex(DATES))
    assert len(p.holdout()) == 36 and p.holdout()[0] == p.holdout_start == DATES[-36]
    assert p.discovery()[0] == DATES[12]  # every trial starts on the same date (MAX_LAG = 12)
    assert p.discovery()[-1] == p.holdout_start  # the end of discovery's last period, not traded


def test_discovery_backtest_uses_no_holdout_decision():
    feats, rets = _panel()
    p = gate.Periods(pd.DatetimeIndex(DATES))
    res = gate.backtest_period(gate.scores(parse("leverage"), 1, feats), feats, rets, p.discovery())
    assert res.weights["decision_at"].max() < p.holdout_start
    assert res.returns.index.max() <= p.holdout_start


def test_a_long_lag_has_no_leading_months_without_a_position():
    feats, rets = _panel()
    p = gate.Periods(pd.DatetimeIndex(DATES))
    res = gate.backtest_period(
        gate.scores(parse("delta(rel_spread, 12)"), 1, feats), feats, rets, p.discovery()
    )
    assert (res.turnover > 0).all() and res.weights["decision_at"].min() == DATES[12]


def test_sharpe_interval_known_value_at_zero():
    r = pd.Series(np.tile([0.01, -0.01], 18))  # Sharpe exactly 0, T = 36
    out = gate.sharpe_interval(r)
    assert out["sharpe_sqrt12"] == pytest.approx(0, abs=1e-12) and out["T"] == 36
    assert out["ci95"][1] == pytest.approx(1.96 * np.sqrt(12 / 36))  # se = sqrt(12 / 36)
    assert out["p_le_0"] == pytest.approx(0.5)


def test_sharpe_interval_covers_the_true_value_about_95_percent_of_the_time():
    rng = np.random.default_rng(3)
    true = 0.2 * np.sqrt(12)
    hits = [
        lo <= true <= hi
        for lo, hi in (
            gate.sharpe_interval(pd.Series(rng.normal(0.2, 1.0, 120)))["ci95"] for _ in range(2000)
        )
    ]
    assert 0.93 < np.mean(hits) < 0.97


# ---- one run with faked LLM calls ----


HYPS = [
    {
        "name": "low_lev",
        "rationale": "WHY_PROPOSED",
        "expression": "leverage",
        "expected_sign": "-",
    },
    {
        "name": "bad",
        "rationale": "WHY_PROPOSED",
        "expression": "lag(leverage, -3)",
        "expected_sign": "+",
    },
    {
        "name": "spread",
        "rationale": "WHY_PROPOSED",
        "expression": "rel_spread",
        "expected_sign": "+",
    },
]


RUN = "p5_" + hashlib.sha256(json.dumps(HYPS, sort_keys=True).encode()).hexdigest()[:10]


def _call(task, version, system, prompt, schema, input_ref):
    if task == "p5_generator":
        assert "leverage" in prompt and "30 bp" in prompt
        return Result("abcdef0123456789", True, {"hypotheses": HYPS}, None, True, 0.0)
    assert "WHY_PROPOSED" not in prompt and "rel_spread" in prompt  # no rationale reaches it
    notes = [{"id": f"{RUN}.h{i:02d}", "note": "n"} for i in (0, 2)]
    return Result("c", True, {"notes": notes}, None, True, 0.0)


def _ref(grid):
    feats, _ = _panel()
    m = feats[feats["decision_at"].isin(grid[:-1])][["decision_at", "cik"]]
    return m.rename(columns={"cik": "entity_id"}).assign(exit_at=pd.NaT)


def test_every_hypothesis_is_counted_and_the_funnel_adds_up(tmp_path):
    ledger = Ledger(tmp_path / "ledger")
    f = run.run(3, ledger, tmp_path / "out", _call, {"bonds": _panel()}, _ref)
    assert f["run_id"] == RUN
    assert ledger.n_trials(f"{RUN}.discovery") == 3  # the unparsed one counts
    assert ledger.trial(f"{RUN}.h01")["status"] == "fail"
    assert (f["proposed"], f["not_parsed"], f["crashed"], f["evaluated"]) == (3, 1, 0, 2)
    assert f["e1_counts_agree"] and f["ledger"] == {"registered": 3, "failed": 1, "completed": 2}
    assert f["passed_discovery"] == 0  # pure noise
    rows = [json.loads(x) for x in (tmp_path / f"out/{RUN}/hypotheses.jsonl").open()]
    assert [r["stage"] for r in rows] == ["evaluated", "proposed", "evaluated"]
    assert rows[1]["stop_reason"].startswith("not parsed") and rows[0]["critic_note"] == "n"
    assert rows[0]["generator_call"] == "abcdef0123456789"


def test_months_without_returns_are_not_traded(tmp_path):
    feats, rets = _panel()
    rets = rets[rets["period_end"] <= DATES[-4]]  # returns stop three months before features
    f = run.run(3, Ledger(tmp_path / "l"), tmp_path / "out", _call, {"bonds": (feats, rets)}, _ref)
    assert f["holdout"][1] == str(DATES[-5].date())  # last traded decision earns DATES[-4]


def test_a_changed_proposal_under_the_same_ids_is_refused(tmp_path):
    ledger = Ledger(tmp_path / "ledger")
    run.run(3, ledger, tmp_path / "a", _call, {"bonds": _panel()}, _ref)
    run._register(ledger, f"{RUN}.discovery", [(f"{RUN}.h00", HYPS[0])], DATES)  # same: fine
    with pytest.raises(RuntimeError):
        other = HYPS[0] | {"expression": "coverage"}
        run._register(ledger, f"{RUN}.discovery", [(f"{RUN}.h00", other)], DATES)


def test_a_warm_rerun_reproduces_the_funnel_on_the_same_trials(tmp_path):
    ledger = Ledger(tmp_path / "ledger")
    a = run.run(3, ledger, tmp_path / "a", _call, {"bonds": _panel()}, _ref)
    b = run.run(3, ledger, tmp_path / "b", _call, {"bonds": _panel()}, _ref)
    assert a == b and ledger.n_trials(f"{RUN}.discovery") == 3
    ra = (tmp_path / f"a/{RUN}/hypotheses.jsonl").read_text()
    assert ra == (tmp_path / f"b/{RUN}/hypotheses.jsonl").read_text()


def test_a_pass_is_judged_once_on_the_holdout(tmp_path, monkeypatch):
    class V:
        verdict, reasons = "PASS", []

    class Ev:
        verdict = V()
        metrics = {"T": 1, "dsr": 1.0, "dsr_project": 1.0, "pbo": 0.1, "n_trials": 3}

    def judge(r, tid, ledger, ref):  # completes the trial as p2 does, then passes it
        if ledger.trial(tid)["status"] != "complete":
            ledger.complete(tid, r.returns.dropna(), {})
        return Ev()

    monkeypatch.setattr(run, "evaluate_strategy", judge)
    monkeypatch.setattr(run, "write_report", lambda ev, out: None)
    ledger = Ledger(tmp_path / "ledger")
    f = run.run(3, ledger, tmp_path / "out", _call, {"bonds": _panel()}, _ref)
    assert f["passed_discovery"] == 2
    assert ledger.n_trials(f"{RUN}.holdout") == 2
    rows = [json.loads(x) for x in (tmp_path / f"out/{RUN}/hypotheses.jsonl").open()]
    held = [r["holdout"] for r in rows if r.get("verdict") == "PASS"]
    assert len(held) == 2 and all(h["T"] == 35 and "not_contradicted" in h for h in held)


def test_a_score_with_no_spread_across_issuers_is_refused():
    feats, rets = _panel()
    p = gate.Periods(pd.DatetimeIndex(DATES))
    with pytest.raises(ValueError, match="barely varies"):
        gate.backtest_period(
            gate.scores(parse("leverage * 0"), 1, feats), feats, rets, p.discovery()
        )


def test_a_generator_answer_of_the_wrong_size_registers_nothing(tmp_path):
    ledger = Ledger(tmp_path / "ledger")
    with pytest.raises(RuntimeError, match="not 4"):
        run.run(4, ledger, tmp_path / "out", _call, {"bonds": _panel()}, _ref)
    assert ledger.events() == []
