"""p1 unit tests on small synthetic inputs (Design 03 §9). No network, no data folder."""

import numpy as np
import pandas as pd
import pytest

from p1_systematic_credit import backtest, data, factors, scoring
from p2_research_validation import bias

UTC = "UTC"


def ts(s):
    return pd.Timestamp(s, tz=UTC)


def test_ttm_from_ytd_and_last_fiscal_year():
    rows = [  # cik, concept, start, end, value, filed
        (1, "OperatingIncomeLoss", "2023-01-01", "2023-12-31", 100.0, "2024-02-20"),
        (1, "OperatingIncomeLoss", "2023-01-01", "2023-06-30", 40.0, "2023-08-01"),
        (1, "OperatingIncomeLoss", "2024-01-01", "2024-06-30", 60.0, "2024-08-01"),
    ]
    f = pd.DataFrame(rows, columns=["cik", "concept", "period_start", "period_end", "value", "f"])
    for c in ("period_start", "period_end"):
        f[c] = pd.to_datetime(f[c])
    f["available_at"] = pd.to_datetime(f.pop("f")).dt.tz_localize(UTC)
    f["unit"], f["first_reported"] = "USD", True
    t = data.ttm_facts(f).set_index("period_end")["value"]
    assert t[pd.Timestamp("2023-12-31")] == 100.0
    assert t[pd.Timestamp("2024-06-30")] == 120.0  # 60 + 100 − 40
    # Available only when the latest of its three inputs was.
    at = data.ttm_facts(f).set_index("period_end")["available_at"]
    assert at[pd.Timestamp("2024-06-30")] == ts("2024-08-01")


def test_quality_negative_ebitda_is_worst_and_coverage_capped():
    fund = pd.DataFrame(
        {
            "ebit": [-10.0, 50.0, 10.0, np.nan],
            "da": [5.0, 0.0, 0.0, 1.0],
            "interest": [1.0, 1.0, 0.0, 1.0],
            "ocf": [1.0, 1.0, 1.0, 1.0],
            "capex": [0.0, 0.0, 0.0, 0.0],
        }
    )
    q = factors.quality(fund, pd.Series([100.0] * 4))
    assert q["leverage"].iloc[:3].tolist() == [50.0, 2.0, 10.0]
    assert np.isnan(q["leverage"].iloc[3])  # missing EBITDA is not "worst"
    assert q["coverage"].iloc[1] == 20.0 and np.isnan(q["coverage"].iloc[2])


def test_merton_hedge_ratio_bounded_and_rises_with_leverage():
    e = pd.Series([900.0, 100.0, 10.0])
    d = pd.Series([100.0, 100.0, 100.0])
    dd, h = factors.merton(e, d, pd.Series([0.4, 0.4, 0.8]), 0.02)
    assert dd.is_monotonic_decreasing
    assert h.between(0, 1).all() and h.is_monotonic_increasing


def _panel(n_dates=3, n=20, seed=0):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2020-01-31 21:00", periods=n_dates, freq="ME", tz=UTC)
    rows = [(t, c, "A" if c % 2 else "B", *rng.normal(size=4)) for t in dates for c in range(n)]
    cols = ["decision_at", "cik", "sector", "rel_spread", "leverage", "dspread_7_1", "duration"]
    p = pd.DataFrame(rows, columns=cols)
    p["coverage"], p["fcf_debt"], p["dspread_6_0"] = np.nan, np.nan, p["dspread_7_1"]
    return p, dates


def test_sector_zscore_mean_zero_sd_one_and_order_invariant():
    p, _ = _panel(n=40)
    keys = [p["decision_at"], p["sector"]]
    z = scoring.zscore(p["leverage"], keys, 0.0)
    g = z.groupby(keys)
    assert np.allclose(g.mean(), 0) and np.allclose(g.std(), 1)
    shuffled = p.sample(frac=1, random_state=1)
    z2 = scoring.zscore(shuffled["leverage"], [shuffled["decision_at"], shuffled["sector"]], 0.0)
    assert np.allclose(z2.sort_index(), z.sort_index())


def test_quintile_weights_sum_and_one_quintile_each():
    p, _ = _panel(n=50)
    sc = scoring.score(p, "bonds", scoring.Spec(sector_neutral=False))
    q = scoring.quintiles(sc)
    assert q.notna().all() and set(q.unique()) == {1, 2, 3, 4, 5}
    w = backtest.weights(sc, q)
    s = w.groupby(["decision_at", w["weight"] > 0])["weight"].sum()
    assert np.allclose(s.abs(), 1.0)
    assert not w.duplicated(["decision_at", "entity_id"]).any()


def test_backtest_lags_one_period_and_charges_turnover():
    p, dates = _panel(n=10)
    sc = p[["decision_at", "cik"]].assign(score=p["cik"].astype(float))  # fixed ranking
    q = scoring.quintiles(sc)
    rets = pd.DataFrame(
        [(t, c, 0.01 * (c - 4.5)) for t in dates[1:] for c in range(10)],
        columns=["period_end", "cik", "ret"],
    )
    feats = sc.rename(columns={"cik": "entity_id"}).assign(feature_available_at=p["decision_at"])
    res = backtest.run(sc, q, rets, feats, dates, one_way_bps=30.0)
    # Q5 = ciks 8, 9 (+0.035, +0.045), Q1 = ciks 0, 1 (−0.045, −0.035): gross 0.08 each period.
    assert np.allclose(res.gross_returns, 0.08)
    # Entering both legs is one unit of one-way turnover; the fixed ranking never trades again.
    assert res.turnover.tolist() == [1.0, 0.0]
    assert np.allclose(res.gross_returns - res.returns, [0.006, 0.0])
    assert bias.check_execution(res).status == "PASS"
    assert bias.check_costs(res).status == "PASS"


def test_perfect_foresight_is_flagged_by_p2():
    p, dates = _panel(n_dates=6, n=30)
    rng = np.random.default_rng(3)
    rets = pd.DataFrame(
        [(t, c, rng.normal(0, 0.02)) for t in dates[1:] for c in range(30)],
        columns=["period_end", "cik", "ret"],
    )
    nxt = dict(zip(dates[:-1], dates[1:], strict=True))
    future = rets.set_index(["period_end", "cik"])["ret"]
    sc = p[["decision_at", "cik"]].copy()
    keys = pd.MultiIndex.from_arrays([sc["decision_at"].map(nxt), sc["cik"]])
    sc["score"] = future.reindex(keys).fillna(0.0).to_numpy(dtype=float)
    feats = sc.rename(columns={"cik": "entity_id"}).assign(feature_available_at=sc["decision_at"])
    res = backtest.run(sc, scoring.quintiles(sc), rets, feats, dates)
    assert bias.check_ic(res.features, res.asset_returns).status == "WARN"


def test_reference_universe_exit_dates():
    g = pd.date_range("2020-01-31 21:00", periods=3, freq="ME", tz=UTC)
    m = pd.DataFrame({"decision_at": [g[0], g[1], g[0], g[1], g[2]], "cik": [1, 1, 2, 2, 2]})
    r = data.reference_universe(m, g).set_index(["entity_id", "decision_at"])["exit_at"]
    assert r[(1, g[0])] == g[2] and pd.isna(r[(2, g[2])])


@pytest.mark.parametrize(
    "sic,expected",
    [
        (6021, "Financials"),
        (1311, "Energy"),
        (2834, "Healthcare"),
        (7372, "Technology"),
        (4911, "Utilities"),
        (4813, "Telecom and media"),
        (5311, "Consumer"),
        (3714, "Industrials"),
    ],
)
def test_sector_map(sic, expected):
    assert data.sector(float(sic)) == expected
