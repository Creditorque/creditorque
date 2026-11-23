"""What the Forge reads besides financials (ADR-0040): the spread series and the quarterly
text of the mock world, the two new transforms, the scripted reader and the mask."""

import numpy as np
import pandas as pd
import pytest

from flywheel import signals as forge
from flywheel.kernel import feature_at
from flywheel.pit import AVAILABLE_AT
from flywheel.world import FILLER_MAX, SPREAD, TEXT, TOPICS, TRUTH, Truth, caused, generate

Q = pd.date_range("2001-03-31", periods=8, freq="QE")


def _wide(records, field):
    rows = records[records["field"] == field]
    return rows.pivot(index="period_end", columns="issuer", values="value")


def _series(values, issuer="A", lag_days=0, field=SPREAD):
    return pd.DataFrame({
        "issuer": issuer, "field": field, "period_end": Q[: len(values)], "value": values,
        AVAILABLE_AT: Q[: len(values)] + pd.Timedelta(days=lag_days),
        "source_id": [f"s:{issuer}:{k}" for k in range(len(values))],
    })  # fmt: skip


def test_momentum_and_volatility_by_hand():
    view = _series([10.0, 13.0, 11.0, 15.0, 14.0, 20.0])
    at = pd.DatetimeIndex([Q[4], Q[5]])
    mom = feature_at(view, SPREAD, "momentum", at)
    assert list(mom["x"]) == [-1.0, 6.0] and mom["fact_ids"].iloc[1] == ["s:A:5", "s:A:4"]
    vol = feature_at(view, SPREAD, "volatility", at)
    # The four moves to Q[4] are 3, -2, 4, -1; to Q[5] they are -2, 4, -1, 6.
    assert list(vol["x"]) == pytest.approx([np.std([3, -2, 4, -1]), np.std([-2, 4, -1, 6])])
    assert vol["fact_ids"].iloc[0] == [f"s:A:{k}" for k in (4, 3, 2, 1, 0)]
    # Too little history: no row, not a shorter window.
    assert feature_at(view, SPREAD, "volatility", pd.DatetimeIndex([Q[3]])).empty
    with pytest.raises(ValueError, match="transform must be one of"):
        feature_at(view, SPREAD, "skew", at)


def test_a_series_feature_uses_only_what_was_public_and_needs_every_quarter():
    late = _series([10.0, 13.0, 11.0, 15.0, 14.0, 20.0], lag_days=10)
    # At Q[5] the value of Q[5] is not public yet: the latest known is Q[4].
    vol = feature_at(late, SPREAD, "volatility", pd.DatetimeIndex([Q[5]]))
    assert list(vol["x"]) == pytest.approx([np.std([3, -2, 4, -1])])
    assert (vol["feature_available_at"] <= Q[5]).all()
    # A quarter missing inside the window: no feature, for either transform that reads it.
    gap = _series([10.0, 13.0, 11.0, 15.0, 14.0, 20.0]).drop(index=4)
    at = pd.DatetimeIndex([Q[5]])
    assert feature_at(gap, SPREAD, "momentum", at).empty
    assert feature_at(gap, SPREAD, "volatility", at).empty
    assert list(feature_at(gap, SPREAD, "change", at)["x"]) == [7.0]  # Q[5] minus Q[1]


def test_tone_and_length_by_hand_and_the_mask():
    text = "I017 quarterly update, 2003-06-30. Leverage rose. Liquidity improved. Margins narrowed."
    assert forge.tone(text) == pytest.approx(1 / 3)  # two unfavourable, one favourable
    assert forge.length(text) == 9  # words: letters only, so the name and the date add one
    assert forge.tone("Management will host a call.") == 0.0
    masked = forge.mask(text)
    assert masked.startswith("[ISSUER] quarterly update, [DATE]. Leverage rose.")
    assert forge.mask("I1042 and I007, not INC or I12") == "[ISSUER] and [ISSUER], not INC or I12"
    assert forge.tone(masked) == forge.tone(text)
    # The word list is the wordings the world uses, and no word is on both sides.
    assert len(forge.FAVOURABLE) == len(forge.UNFAVOURABLE) == len(TOPICS)
    assert not forge.FAVOURABLE & forge.UNFAVOURABLE


def test_the_world_has_one_spread_and_one_text_per_issuer_and_quarter_public_at_quarter_end():
    r = generate(3, n_issuers=30, n_quarters=20).records
    for field in (SPREAD, TEXT):
        rows = r[r["field"] == field]
        assert len(rows) == 30 * 20 and not rows.duplicated(["issuer", "period_end"]).any()
        assert (rows[AVAILABLE_AT] == rows["period_end"]).all() and rows["source_id"].is_unique
    texts = r.loc[r["field"] == TEXT, "value"]
    # Masking changes every text and no text's tone.
    assert all(forge.mask(x) != x and forge.tone(forge.mask(x)) == forge.tone(x) for x in texts)
    assert all("I0" not in forge.mask(x) and "20" not in forge.mask(x) for x in texts)
    n = len(TOPICS)
    assert set(texts.map(forge.length)) <= {3 + sum(len(t.split()) + len(y.split()) for t, y, _
                                                    in TOPICS) + 5 * k
                                            for k in range(FILLER_MAX + 1)}  # fmt: skip
    assert set(texts.map(forge.tone)) <= {(2 * k - n) / n for k in range(n + 1)}


def test_the_market_records_leave_the_rest_of_the_world_unchanged():
    a = generate(5, n_issuers=40, n_quarters=24).records
    b = generate(5, n_issuers=40, n_quarters=24, truth=Truth(spread_noise=0.0, tone_corr=0.0))
    rest = lambda r: r[~r["field"].isin([SPREAD, TEXT])].reset_index(drop=True)  # noqa: E731
    pd.testing.assert_frame_equal(rest(a), rest(b.records))
    # ... and as the generator of system v1.7.0 made it, before these records existed: values
    # pinned from that version (seed 7, 40 issuers, 24 quarters), whose shocks hit an exposed
    # issuer with probability 0.3 (0.5 since ADR-0041, from the same random draws).
    old = rest(generate(7, n_issuers=40, n_quarters=24, truth=Truth(shock_hazard=0.3)).records)
    dg = old[old["field"] == "downgrade"]
    lev7 = old.loc[old["field"] == TRUTH.factor, "value"].astype(float).sum()
    assert (len(old), len(dg), round(float(lev7), 6)) == (11602, 45, 2408.926239)
    assert str(dg["period_end"].max().date()) == "2006-12-12"
    assert "".join(sorted(dg["issuer"]))[-12:] == "I035I036I036"
    # Without noise the spread is the leverage of the same quarter, 45 days before its report.
    lev = _wide(b.records, TRUTH.factor).astype(float)
    spread = _wide(b.records, SPREAD).astype(float)
    np.testing.assert_allclose(spread.to_numpy(), TRUTH.spread_per_turn * lev.to_numpy())


def test_spread_change_and_tone_follow_the_cause_and_the_decoys_do_not():
    cause, change, vol, tone, length, last = [], [], [], [], [], []
    for seed in range(200, 204):
        r = generate(seed, n_quarters=60).records
        lev, spread = _wide(r, TRUTH.factor).astype(float), _wide(r, SPREAD).astype(float)
        text = _wide(r, TEXT)
        keep = slice(TRUTH.horizon_q, None)
        cause.append(lev.diff(4).iloc[keep].to_numpy().ravel())
        change.append(spread.diff(4).iloc[keep].to_numpy().ravel())
        vol.append(spread.diff().rolling(4).std(ddof=0).iloc[keep].to_numpy().ravel())
        tone.append(text.map(forge.tone).iloc[keep].to_numpy().ravel())
        length.append(text.map(forge.length).iloc[keep].to_numpy().ravel())
        last.append(lev.diff().iloc[keep].to_numpy().ravel() ** 2)
    cause, change, vol, tone, length, last = map(
        np.concatenate, (cause, change, vol, tone, length, last)
    )
    corr = lambda x, y: float(np.corrcoef(x, y)[0, 1])  # noqa: E731
    n = len(cause)  # 4 x 200 x 56 = 44,800: a correlation of zero has a standard error of 0.005
    assert n == 4 * 200 * 56
    # Known values: 0.7 by the stated noise; the tone is 0.6 before rounding to whole sentences.
    assert corr(change, cause) == pytest.approx(0.70, abs=0.01)
    assert 0.55 < corr(tone, cause) < 0.60
    # The decoys carry nothing about the 4-quarter change to the decision date, its size
    # included (the hazard is convex in it).
    for decoy in (vol, length):
        assert abs(corr(decoy, cause)) < 0.02 and abs(corr(decoy, cause**2)) < 0.02
    # Volatility is not a perfect decoy: it grows with the size of the last quarter's move,
    # which is part of the next quarters' changes (about 0.07 on 4 million rows). Length is.
    assert 0.03 < corr(vol, last) < 0.11 and abs(corr(length, last)) < 0.02
    assert caused(SPREAD, "change") and caused(TEXT, "tone") and caused(TRUTH.factor, "level")
    assert caused(SPREAD, "momentum")
    assert not caused(SPREAD, "volatility") and not caused(TEXT, "length")
    assert not caused(TRUTH.noise_fields[0], "change")


def test_the_forge_lists_makes_and_refuses_by_family():
    store = forge.PITStore()
    world = generate(0, n_issuers=30, n_quarters=40)
    store.append(world.records, at=world.records[AVAILABLE_AT].min())
    cal, t = world.quarter_ends, world.quarter_ends[30]
    made = {(r["field"], r["transform"]) for r in forge.recipes()}
    assert {(SPREAD, "change"), (SPREAD, "momentum"), (SPREAD, "volatility"),
            (TEXT, "tone"), (TEXT, "length")} <= made and len(made) == 27  # fmt: skip
    assert (SPREAD, "level") not in made and (TRUTH.factor, "volatility") not in made
    base = {"target": "downgrade_4q", "horizon_q": 4}
    for field, transform in ((SPREAD, "change"), (TEXT, "tone")):
        recipe = {"field": field, "transform": transform, **base}
        scores = forge.score(store, recipe, t, cal)
        assert len(scores) == 30 and all(0 < s.p < 1 and s.as_of == t for s in scores)
        # The feature of the decision at t is the record of t itself: fresher than a report.
        assert all(s.fact_ids[0].endswith(str(t.date())) for s in scores)
        hist = forge.history(store, recipe, t, cal)
        assert hist["decision_at"].max() + pd.offsets.QuarterEnd(4) <= t
    for field, transform in ((SPREAD, "level"), (TRUTH.factor, "volatility"), (TEXT, "level")):
        with pytest.raises(ValueError):
            forge.score(store, {"field": field, "transform": transform, **base}, t, cal)
