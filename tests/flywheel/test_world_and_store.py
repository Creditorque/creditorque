"""Build step 1 (Design 08 §6): the mock world states its truth one way, and the PIT store
never shows a record before its ``available_at``."""

import numpy as np
import pandas as pd
import pytest

from flywheel.pit import AVAILABLE_AT
from flywheel.run import NULL_TRUTH
from flywheel.store import PITStore
from flywheel.world import COLUMNS, FIELDS, NOISE_FIELDS, TRUTH, Truth, generate

LOAD_AT = pd.Timestamp("2000-01-01")  # the whole world is appended once, before any record


@pytest.fixture(scope="module")
def world():
    return generate(seed=0)


@pytest.fixture(scope="module")
def store(world):
    s = PITStore()
    s.append(world.records, at=LOAD_AT)
    return s


def _wide(records, field):
    return records[records["field"] == field].pivot(
        index="period_end", columns="issuer", values="value"
    )


def _downgrade_quarters(records):
    """(quarter end x issuer) 0/1: a downgrade happened in that quarter."""
    dg = records[records["field"] == "downgrade"]
    q = dg["period_end"] + pd.offsets.QuarterEnd(0)
    hit = pd.crosstab(q, dg["issuer"]) > 0
    lev = _wide(records, TRUTH.factor)
    return hit.reindex(index=lev.index, columns=lev.columns, fill_value=False)


def _logit(x, y):
    """Newton fit of y ~ logistic(a + b x); returns (a, b) and their standard errors."""
    X = np.column_stack([np.ones_like(x), x])
    beta = np.zeros(2)
    for _ in range(25):
        p = 1 / (1 + np.exp(-X @ beta))
        beta += np.linalg.solve(X.T @ (X * (p * (1 - p))[:, None]), X.T @ (y - p))
    p = 1 / (1 + np.exp(-X @ beta))
    se = np.sqrt(np.diag(np.linalg.inv(X.T @ (X * (p * (1 - p))[:, None]))))
    return beta, se


def _pooled_fit(field, shift, seeds=range(8), truth=TRUTH):
    """Fit quarter-q downgrades on the reported 4-quarter change to quarter q-1+shift."""
    xs, ys = [], []
    for s in seeds:
        r = generate(seed=s, truth=truth).records
        driver = _wide(r, field).diff(TRUTH.horizon_q).shift(1 - shift)
        hit = _downgrade_quarters(r)
        x, y = driver.to_numpy(), hit.to_numpy(dtype=float)
        ok = ~np.isnan(x)
        xs.append(x[ok])
        ys.append(y[ok])
    return _logit(np.concatenate(xs), np.concatenate(ys))


# --- the world -------------------------------------------------------------------------


def test_same_seed_same_world_other_seed_differs(world):
    pd.testing.assert_frame_equal(world.records, generate(seed=0).records)
    assert not world.records["value"].equals(generate(seed=1).records["value"])


def test_records_hold_only_observable_fields(world):
    assert tuple(world.records.columns) == COLUMNS
    assert set(world.records["field"]) == set(FIELDS)
    assert world.records["source_id"].is_unique


def test_lags_are_as_stated(world):
    r = world.records
    lag = (r[AVAILABLE_AT] - r["period_end"]).dt.days
    fin = r["field"].isin([TRUTH.factor, *NOISE_FIELDS])
    assert (lag[fin] == TRUTH.report_lag_days).all()
    assert (lag[~fin] == 0).all()  # downgrades on the day, returns at the quarter end


def test_downgrade_rate_is_about_five_percent_a_year():
    # Defining property, averaged over seeds: 200 x 40 quarters at 5% a year is ~100 events.
    counts = [(generate(seed=s).records["field"] == "downgrade").sum() for s in range(10)]
    annual = np.mean(counts) / (200 * 40) * 4
    assert 0.04 < annual < 0.06
    assert min(counts) > 60


def test_fit_recovers_the_stated_truth():
    # Pooled over seeds, a logistic of quarter-q downgrades on the change to q-1 must give back
    # a and b within 3 standard errors. A generator that shifted the cause would fail.
    (a, b), (se_a, se_b) = _pooled_fit(TRUTH.factor, shift=0)
    assert abs(b - TRUTH.b) < 3 * se_b
    assert abs(a - TRUTH.a) < 3 * se_a


def test_the_cause_is_aligned_one_quarter_before_the_downgrade():
    # Shifting the driver a quarter either way must weaken the fit clearly.
    b0 = _pooled_fit(TRUTH.factor, shift=0)[0][1]
    for shift in (-1, 1):
        assert _pooled_fit(TRUTH.factor, shift=shift)[0][1] < 0.85 * b0


@pytest.mark.parametrize("field", NOISE_FIELDS[:3])
def test_decoys_do_not_drive_downgrades(field):
    (_, b), (_, se_b) = _pooled_fit(field, shift=0)
    assert abs(b) < 4 * se_b


def test_a_world_with_no_cause_has_no_slope():
    (_, b), (_, se_b) = _pooled_fit(TRUTH.factor, shift=0, truth=NULL_TRUTH)
    assert abs(b) < 4 * se_b


@pytest.mark.parametrize("lag", [TRUTH.report_lag_days, 0, 88])
def test_every_downgrade_falls_after_its_cause_is_published_and_before_quarter_end(lag):
    r = generate(seed=0, truth=Truth(report_lag_days=lag)).records
    dg = r[r["field"] == "downgrade"]
    assert len(dg) > 50
    q_end = dg["period_end"] + pd.offsets.QuarterEnd(0)
    prev_report = q_end - pd.offsets.QuarterEnd() + pd.Timedelta(days=lag)
    assert (dg[AVAILABLE_AT] > prev_report).all()
    assert (dg[AVAILABLE_AT] < q_end).all()


@pytest.mark.parametrize("lag", [-1, 89])
def test_a_report_lag_that_leaves_no_day_for_a_downgrade_is_rejected(lag):
    with pytest.raises(ValueError, match="report_lag_days"):
        generate(seed=0, n_issuers=2, n_quarters=8, truth=Truth(report_lag_days=lag))


def test_the_loss_is_booked_exactly_in_the_quarter_of_each_downgrade(world):
    ret = _wide(world.records, "return")
    expected = TRUTH.carry_q - TRUTH.downgrade_loss * _downgrade_quarters(world.records)
    np.testing.assert_allclose(ret.to_numpy(), expected.to_numpy(dtype=float), atol=1e-12)


def test_the_intercept_gives_five_percent_a_year():
    # The stated calibration: E[logistic(a + b D)] with D ~ N(0, 2 step_sd) is 5% a year.
    d = np.linspace(-6, 6, 20001) * 2 * TRUTH.step_sd
    w = np.exp(-0.5 * (d / (2 * TRUTH.step_sd)) ** 2)
    q = np.sum(w / (1 + np.exp(-(TRUTH.a + TRUTH.b * d)))) / w.sum()
    assert abs((1 - (1 - q) ** 4) - 0.05) < 0.001


def test_decoys_have_the_same_distribution_as_the_factor(world):
    # A spec cannot tell a decoy from the factor by its scale, only by its link to downgrades.
    sd = {f: _wide(world.records, f).diff(TRUTH.horizon_q).stack().std() for f in FIELDS[:11]}
    assert all(abs(v - 2 * TRUTH.step_sd) < 0.02 for v in sd.values())


# --- the store: look-ahead ------------------------------------------------------------


def test_as_of_never_returns_a_future_record(world, store):
    rng = np.random.default_rng(1)
    lo, hi = world.records[AVAILABLE_AT].min(), world.records[AVAILABLE_AT].max()
    for t in lo + (hi - lo) * rng.random(25):
        seen = store.as_of(t)
        assert (seen[AVAILABLE_AT] <= t).all()
        assert len(seen) == (world.records[AVAILABLE_AT] <= t).sum()


def test_at_each_quarter_end_the_newest_financials_are_the_previous_quarter(store, world):
    for k in range(1, len(world.quarter_ends)):
        t = world.quarter_ends[k]
        seen = store.as_of(t)
        assert (
            seen.loc[seen["field"] == TRUTH.factor, "period_end"].max() == world.quarter_ends[k - 1]
        )


def test_financials_appear_45_days_after_the_quarter_not_before(store, world):
    q = world.quarter_ends[8]
    due = q + pd.Timedelta(days=TRUTH.report_lag_days)

    def has(t):
        s = store.as_of(t)
        return ((s["field"] == TRUTH.factor) & (s["period_end"] == q)).any()

    assert not has(due - pd.Timedelta(seconds=1))
    assert has(due)


def test_every_downgrade_is_visible_on_its_day_and_not_the_day_before(store, world):
    for _, d in world.records[world.records["field"] == "downgrade"].iterrows():
        before = store.as_of(d[AVAILABLE_AT] - pd.Timedelta(days=1))
        assert d["source_id"] not in set(before["source_id"])
        assert d["source_id"] in set(store.as_of(d[AVAILABLE_AT])["source_id"])


def test_editing_a_read_or_the_appended_frame_does_not_change_the_store():
    s = PITStore()
    records = _row()
    s.append(records, at=LOAD_AT)
    records.loc[:, "value"] = 99.0  # the caller's frame after append
    read = s.as_of("2002-01-01")
    read.loc[:, "value"] = 98.0  # a read
    assert s.as_of("2002-01-01")["value"].tolist() == [1.0]


# --- the store: append only -----------------------------------------------------------


def _row(**kw):
    base = {
        "issuer": "I000",
        "field": TRUTH.factor,
        "period_end": pd.Timestamp("2001-03-31"),
        "value": 1.0,
        AVAILABLE_AT: pd.Timestamp("2001-05-15"),
        "source_id": "fin:I000:test",
    }
    return pd.DataFrame([{**base, **kw}])


def test_append_keeps_earlier_rows_and_rejects_a_reused_source_id():
    s = PITStore()
    s.append(_row(), at=LOAD_AT)
    s.append(_row(source_id="fin:I000:test2", value=2.0), at=LOAD_AT)
    with pytest.raises(ValueError, match="already stored"):
        s.append(_row(value=9.0), at=LOAD_AT)  # a silent overwrite of an earlier fact
    assert s.as_of("2002-01-01")["value"].tolist() == [1.0, 2.0]


def test_duplicate_source_ids_within_one_batch_are_rejected():
    with pytest.raises(ValueError, match="already stored"):
        PITStore().append(pd.concat([_row(), _row(value=2.0)]), at=LOAD_AT)


def test_a_missing_source_id_is_rejected():
    with pytest.raises(ValueError, match="source_id must be set"):
        PITStore().append(_row(source_id=None), at=LOAD_AT)


def test_a_back_dated_record_is_rejected_so_past_reads_stay_the_same():
    s = PITStore()
    s.append(_row(), at=LOAD_AT)
    before = s.as_of("2001-06-01")
    with pytest.raises(ValueError, match="dated before the append time"):
        s.append(
            _row(
                source_id="late",
                period_end=pd.Timestamp("2001-04-30"),
                **{AVAILABLE_AT: pd.Timestamp("2001-05-01")},
            ),
            at="2001-07-01",
        )
    pd.testing.assert_frame_equal(s.as_of("2001-06-01"), before)


@pytest.mark.parametrize("at", [pd.NaT, None, float("nan")])
def test_an_unset_append_time_is_rejected(at):
    with pytest.raises(ValueError, match="append time must be set"):
        PITStore().append(_row(), at=at)


def test_the_append_clock_never_moves_back():
    s = PITStore()
    s.append(_row(), at="2001-05-15")
    with pytest.raises(ValueError, match="earlier than the previous append"):
        s.append(
            _row(source_id="x2", **{AVAILABLE_AT: pd.Timestamp("2001-06-01")}), at="2001-05-14"
        )


def test_a_rejected_append_leaves_the_store_unchanged():
    s = PITStore()
    s.append(_row(), at=LOAD_AT)
    bad = pd.concat([_row(source_id="ok2"), _row(source_id="bad", **{AVAILABLE_AT: pd.NaT})])
    with pytest.raises(ValueError):
        s.append(bad, at=LOAD_AT)
    assert s.as_of("2002-01-01")["source_id"].tolist() == ["fin:I000:test"]
    s.append(_row(source_id="ok2"), at=LOAD_AT)  # the rejected batch did not reserve its ids


@pytest.mark.parametrize(
    "bad, msg",
    [
        ({AVAILABLE_AT: pd.NaT}, "must be set"),
        ({AVAILABLE_AT: pd.Timestamp("2001-03-30")}, "before its period ended"),
        ({AVAILABLE_AT: "2001-05-15"}, "must be a datetime column"),
        ({"period_end": "2001-03-31"}, "must be a datetime column"),
    ],
)
def test_append_rejects_records_without_valid_times(bad, msg):
    with pytest.raises(ValueError, match=msg):
        PITStore().append(_row(**bad), at=LOAD_AT)


def test_append_rejects_missing_columns():
    with pytest.raises(ValueError, match="missing columns"):
        PITStore().append(_row().drop(columns=[AVAILABLE_AT]), at=LOAD_AT)


def test_the_store_has_no_length_that_would_count_future_rows(store):
    assert not hasattr(store, "__len__")


def test_issuer_effect_persists_keeps_the_rate_and_leaves_the_fields_alone():
    # ADR-0033 stage 2 null: downgrades cluster in issuers, at the same 5% a year, and no field
    # changes, so no field can explain them.
    # Intercept solved for 5% downgrades a year when the effect's log-odds sd is 1.
    issuer_null = lambda: Truth(a=-4.8294, b=0.0, issuer_sd=1.0)  # noqa: E731

    plain, pers = (
        pd.concat([generate(s, truth=t).records.assign(seed=s) for s in range(5)])
        for t in (NULL_TRUTH, issuer_null())
    )
    is_fin = plain["field"].isin([TRUTH.factor, *NOISE_FIELDS])
    pd.testing.assert_frame_equal(
        plain[is_fin].reset_index(drop=True),
        pers[pers["field"].isin([TRUTH.factor, *NOISE_FIELDS])].reset_index(drop=True),
    )

    def per_issuer(r):
        n = r[r["field"] == "downgrade"].groupby(["seed", "issuer"]).size()
        return n.reindex(pd.MultiIndex.from_product([range(5), r["issuer"].unique()]), fill_value=0)

    a, b = per_issuer(plain), per_issuer(pers)
    assert b.mean() == pytest.approx(a.mean(), rel=0.15)  # 40 quarters x 1.27% = 0.51 each
    assert a.var() / a.mean() < 1.2  # independent quarters: close to Poisson
    assert b.var() / b.mean() > 1.5  # a persistent effect: some issuers downgrade repeatedly


def test_a_cause_that_stops_changes_nothing_before_and_removes_the_effect_after():
    stop = 20
    cut = generate(seed=3).quarter_ends[stop - 1]  # the last quarter with the cause
    a, b = generate(seed=3).records, generate(seed=3, truth=Truth(stop_q=stop)).records
    from flywheel.world import FINANCIAL_FIELDS

    fin = lambda r: r[r["field"].isin(FINANCIAL_FIELDS)].reset_index(drop=True)  # noqa: E731
    pd.testing.assert_frame_equal(fin(a), fin(b))  # every financial value is the same
    # Up to the stop the same issuers are downgraded in the same quarters (the day within the
    # quarter is drawn after all downgrades, so it may differ) and the returns are the same.
    hit_a, hit_b = _downgrade_quarters(a).to_numpy(), _downgrade_quarters(b).to_numpy()
    assert (hit_a[:stop] == hit_b[:stop]).all() and (hit_a[stop:] != hit_b[stop:]).any()
    ret = lambda r: r[(r["field"] == "return") & (r["period_end"] <= cut)]  # noqa: E731
    pd.testing.assert_frame_equal(ret(a).reset_index(drop=True), ret(b).reset_index(drop=True))
    # After it the factor no longer moves the hazard: pooled over 8 worlds the slope on the
    # driver is within 2 standard errors of zero, and downgrades stay near 5% a year.
    xs, ys = [], []
    for s in range(8):
        r = generate(seed=s, truth=Truth(stop_q=stop)).records
        x = _wide(r, TRUTH.factor).diff(TRUTH.horizon_q).shift(1).to_numpy()[stop:]
        y = _downgrade_quarters(r).to_numpy(dtype=float)[stop:]
        xs.append(x.ravel())
        ys.append(y.ravel())
    x, y = np.concatenate(xs), np.concatenate(ys)
    beta, se = _logit(x, y)
    assert abs(beta[1]) < 2 * se[1]
    assert 0.04 < 1 - (1 - y.mean()) ** 4 < 0.06
