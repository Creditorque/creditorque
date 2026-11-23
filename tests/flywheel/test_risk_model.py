"""The risk model of Systematic Credit (ADR-0042): one theme's active weights sum to at most
``THEME_CAP`` in size, before and after execution."""

import numpy as np
import pandas as pd
import pytest

from flywheel import know
from flywheel.contracts import Score
from flywheel.invest import COST, MAX_TURNOVER, THEME_CAP, Invest, theme_limit, theme_weight
from flywheel.learn import Learn
from flywheel.pit import AVAILABLE_AT

Q = pd.date_range("2001-03-31", periods=40, freq="QE")
N = 200
NAMES = [f"I{k:03d}" for k in range(N)]
CTX = dict.fromkeys(NAMES)
THEMES = {"energy": tuple(NAMES[:10]), "rates": tuple(NAMES[10:20])}


def _score(issuer, t, p, spec="skill-x"):
    return Score(issuer, t, "downgrade", p, 0.05, spec, ())


def test_theme_limit_scales_one_theme_by_one_factor_and_leaves_the_rest():
    target = pd.Series(-1 / N, index=NAMES[:25])  # 10 of energy, 10 of rates, 5 of no theme
    target[NAMES[10:14]] = 0.0  # rates holds 6 underweights: 3.0% of the book
    out, check = theme_limit(target, THEMES)
    assert check == "scaled energy 0.500, rates 0.833"  # 2.5 / 5.0 and 2.5 / 3.0
    assert out[NAMES[:10]].tolist() == pytest.approx([-0.5 / N] * 10)
    assert theme_weight(out, THEMES["rates"]) == pytest.approx(THEME_CAP)
    assert out[NAMES[20:25]].tolist() == [-1 / N] * 5  # no theme, no group cap
    # At the cap exactly (5 full underweights) nothing is scaled.
    five = pd.Series(-1 / N, index=NAMES[:5])
    kept, check = theme_limit(five, THEMES)
    assert check == "pass" and kept.equals(five)
    assert theme_limit(target, {})[1] == "pass"


def test_an_issuer_in_two_themes_leaves_both_within_the_cap():
    themes = {"a": tuple(NAMES[:8]), "b": tuple(NAMES[4:12])}
    out, _ = theme_limit(pd.Series(-1 / N, index=NAMES[:12]), themes)
    assert all(theme_weight(out, m) <= THEME_CAP + 1e-15 for m in themes.values())
    assert theme_weight(out, themes["b"]) == pytest.approx(THEME_CAP)


def test_invest_holds_half_of_a_theme_that_fires_whole_and_charges_what_it_trades():
    t = Q[16]
    inv = Invest()
    dec = inv.run(t, [_score(i, t, 0.6) for i in THEMES["energy"]], CTX, THEMES)
    assert len(dec) == 10 and all(d.size == pytest.approx(-0.5 / N) for d in dec)
    assert dec[0].rail_checks == {"position_limit": "pass", "theme_limit": "scaled energy 0.500",
                                  "turnover_limit": "pass"}  # fmt: skip
    assert sum(d.cost for d in dec) == pytest.approx(2 * COST * THEME_CAP)
    # The same scores a turn later: the book is at the target, nothing trades, the cap binds.
    assert inv.run(Q[17], [_score(i, Q[17], 0.6) for i in THEMES["energy"]], CTX, THEMES) == []
    assert inv.checks["theme_limit"] == "scaled energy 0.500"
    # Six names cool: the four still hot fill the cap (4 full underweights are 2.0%).
    hot = THEMES["energy"][:4]
    scores = [_score(i, Q[18], 0.6 if i in hot else 0.01) for i in THEMES["energy"]]
    dec = inv.run(Q[18], scores, CTX, THEMES)
    assert {d.issuer: d.action for d in dec} == {
        i: "underweight" if i in hot else "restore" for i in THEMES["energy"]
    }
    assert theme_weight(inv.active, THEMES["energy"]) == pytest.approx(4 / N)
    assert inv.checks["theme_limit"] == "pass"


def test_without_themes_the_book_is_the_one_before_the_risk_model():
    t = Q[16]
    scores = [_score(i, t, 0.6) for i in NAMES[:8]]
    capped, free = Invest(), Invest()
    capped.run(t, scores, CTX, {"other": tuple(NAMES[100:110])})
    free.run(t, scores, CTX)
    assert capped.active.equals(free.active) and free.checks["theme_limit"] == "pass"


def test_the_cap_holds_after_execution_at_every_turn_and_ownership_still_sums():
    # Random scores over 30 turns at three levels (hot, in the hold band, cold), enough of
    # them hot that the turnover limit scales most turns: the book after execution, as
    # Outcomes builds it from the decisions, never holds a theme above the cap.
    rng = np.random.default_rng(0)
    inv, learn = Invest(), Learn()
    bound = scaled = trimmed = 0
    for t in Q[:30]:
        u = rng.random(N)
        u[:20] *= 0.45  # the themes fire far more often
        p = np.where(u < 0.15, 0.6, np.where(u < 0.35, 0.07, 0.01))  # edges 0.55, 0.02, -0.04
        scores = [_score(i, t, float(p[k]), f"s{k % 3}") for k, i in enumerate(NAMES)]
        dec = inv.run(t, scores, CTX, THEMES)
        learn.record(dec, scores)
        bound += inv.checks["theme_limit"] != "pass"
        scaled += inv.checks["turnover_limit"] != "pass"
        assert sum(abs(d.cost) for d in dec) <= 2 * COST * MAX_TURNOVER + 1e-15
        for members in THEMES.values():
            assert theme_weight(learn.book, members) <= THEME_CAP + 1e-12
        for issuer, shares in learn.owners.items():  # ownership still adds up to the book
            assert sum(shares.values()) == pytest.approx(learn.book[issuer], abs=1e-15)
        # A weight trimmed by the theme limit alone: a restore that names no spec, in a
        # theme, in a turn whose record names the limit; it opens no account of its own.
        for d in dec:
            if d.action == "restore" and not d.reasons:
                trimmed += 1
                assert d.issuer in NAMES[:20] and d.sources == () and d.size < 0
                assert d.rail_checks["theme_limit"] != "pass"
    assert bound > 10 and scaled > 10 and trimmed > 10
    assert "unattributed" not in learn.accounts


def test_know_groups_issuers_by_theme_from_published_and_pm_links():
    links = pd.DataFrame(
        [("B", "energy", "link:B:energy", Q[0]), ("A", "energy", "link:A:energy", Q[0]),
         ("C", "rates", "note:link-pm-C", Q[0])],
        columns=["issuer", "theme", "source_id", AVAILABLE_AT],
    )  # fmt: skip
    lay = know.Layer(links, pd.DataFrame(columns=["theme", "day", "source_id"]))
    assert know.themes(lay) == {"energy": ("A", "B"), "rates": ("C",)}
