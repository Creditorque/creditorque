"""Offline tests for the data layer on synthetic inputs (no network)."""

from __future__ import annotations

import json
import zipfile

import pandas as pd
import pytest

from common import calendar, cusip_map, store, universe, xbrl
from common.fetch import fred, prices
from common.pit import AVAILABLE_AT


@pytest.fixture(autouse=True)
def tmp_data(tmp_path, monkeypatch):
    monkeypatch.setenv("CREDIT_LAB_DATA", str(tmp_path))


def ts(s):
    return pd.Timestamp(s, tz="UTC")


# ---- calendar ----


def test_decision_time_is_last_trading_day_after_close():
    d = calendar.decision_times("2024-03-01", "2024-03-31")
    # 2024-03-29 is Good Friday: the last trading day of March 2024 is Thursday the 28th.
    assert list(d) == [ts("2024-03-28 21:00")]


def test_decision_times_leave_out_an_unfinished_month():
    d = calendar.decision_times("2024-01-01", "2024-02-20")
    assert list(d) == [ts("2024-01-31 21:00")]


def test_next_trading_close_skips_weekend_and_holiday():
    t = ts("2024-08-30 21:00")  # Friday; Monday 2024-09-02 is Labor Day
    assert calendar.next_trading_close(t) == pd.Timestamp("2024-09-03 16:00", tz=calendar.ET)


def test_holidays_and_special_closures():
    days = calendar.trading_days("2018-12-03", "2018-12-07")
    assert pd.Timestamp("2018-12-05") not in days and len(days) == 4
    assert pd.Timestamp("2022-06-20") not in calendar.trading_days("2022-06-17", "2022-06-21")
    # New Year's Day on a Saturday: NYSE stays open on Friday 31 December.
    assert pd.Timestamp("2021-12-31") in calendar.trading_days("2021-12-30", "2021-12-31")


def test_fred_release_lag_is_next_trading_morning():
    out = calendar.next_business_morning(["2024-08-30"])
    assert out[0] == pd.Timestamp("2024-09-03 09:00", tz=calendar.ET)


# ---- xbrl ----


def fact(end, val, accn, filed, form="10-Q", start=None):
    d = {"end": end, "val": val, "accn": accn, "form": form, "filed": filed, "fy": 2020, "fp": "Q1"}
    return d | ({"start": start} if start else {})


def company(cik, debt_facts, concept="LongTermDebt"):
    return {"cik": cik, "facts": {"us-gaap": {concept: {"units": {"USD": debt_facts}}}}}


def test_first_reported_and_restatement_rows():
    rows = xbrl.company_rows(
        company(
            1,
            [
                fact("2020-03-31", 5e8, "a1", "2020-05-01"),
                fact(
                    "2020-03-31", 6e8, "a2", "2021-02-15", form="10-K"
                ),  # restated in a later filing
                fact("2020-03-31", 5e8, "a1", "2020-05-01"),  # duplicate within a filing
                fact("2020-03-31", 1e9, "x", "2020-05-01", form="8-K"),  # not a periodic form
            ],
        )
    )
    df = xbrl.normalize(rows)
    assert len(df) == 2
    first = df[df["first_reported"]].iloc[0]
    assert first["value"] == 5e8 and first["accn"] == "a1"
    # End of the filing date in New York (EDT in May): 23:59:59-04:00.
    assert first[AVAILABLE_AT] == pd.Timestamp("2020-05-02 03:59:59", tz="UTC")


def test_from_zip_drops_small_issuers_and_misdated_facts(tmp_path):
    path = tmp_path / "cf.zip"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(
            "CIK1.json",
            json.dumps(
                company(
                    1,
                    [
                        fact("2020-03-31", 5e8, "a1", "2020-05-01"),
                        fact("2030-12-31", 5e8, "a1", "2020-05-01"),  # period ends after filing
                    ],
                )
            ),
        )
        small = company(2, [fact("2020-03-31", 1e6, "b", "2020-05-01")])
        z.writestr("CIK2.json", json.dumps(small))
    df, stats = xbrl.from_zip(path)
    assert set(df["cik"]) == {1} and len(df) == 1
    assert stats["candidates"] == 1 and stats["dropped_early"] == 1


def test_duration_facts_keyed_by_start_and_end():
    rows = xbrl.company_rows(
        company(
            1,
            [
                fact("2020-03-31", 1.0, "a1", "2020-05-01", start="2020-01-01"),  # Q1
                fact("2020-03-31", 2.0, "a2", "2020-05-02", start="2019-04-01"),  # trailing year
                fact("2020-03-31", 1.5, "a3", "2021-05-01", start="2020-01-01"),  # Q1 restated
            ],
            concept="OperatingIncomeLoss",
        )
    )
    df = xbrl.normalize(rows)
    first = df[df["first_reported"]].set_index("accn")["value"]
    assert first.to_dict() == {"a2": 2.0, "a1": 1.0}


def test_early_fact_dropped_before_first_reported():
    rows = xbrl.company_rows(
        company(
            1,
            [
                fact("2020-06-30", 5e8, "a1", "2020-05-01"),  # filed before its period ended
                fact("2020-06-30", 5e8, "a2", "2020-08-01"),
            ],
        )
    )
    df = xbrl.normalize(rows)
    assert len(df) == 1 and df["first_reported"].iloc[0] and df.attrs["dropped_early"] == 1


# ---- universe ----


def facts_for(spec):
    """spec: list of (cik, concept, period_end, value, filed)."""
    rows = [(c, k, "USD", None, e, v, f"{c}-{f}", "10-Q", 2020, "Q1", f) for c, k, e, v, f in spec]
    return xbrl.normalize(rows)


def test_total_debt_uses_latest_period_known_and_fallback():
    facts = facts_for(
        [
            (1, "LongTermDebt", "2020-03-31", 100e6, "2020-05-01"),
            (1, "LongTermDebt", "2020-06-30", 200e6, "2020-08-01"),  # not yet known on 2020-06-30
            (2, "LongTermDebtNoncurrent", "2020-03-31", 300e6, "2020-05-01"),
            (2, "DebtCurrent", "2020-03-31", 50e6, "2020-05-01"),
            (3, "LongTermNotesPayable", "2020-03-31", 700e6, "2020-05-01"),  # fallback tags
            (3, "NotesPayableCurrent", "2020-03-31", 20e6, "2020-05-01"),
            (4, "DebtAndCapitalLeaseObligations", "2020-03-31", 900e6, "2020-05-01"),
            (4, "LongTermNotesPayable", "2020-03-31", 1e6, "2020-05-01"),  # total tag wins
        ]
    )
    d = universe.total_debt_as_of(universe.debt_facts(facts), ts("2020-06-30 21:00"))
    assert d.loc[1, "total_debt"] == 100e6
    assert d.loc[2, "total_debt"] == 350e6
    assert d.loc[3, "total_debt"] == 720e6
    assert d.loc[4, "total_debt"] == 900e6


def test_total_debt_falls_back_to_latest_complete_period():
    facts = facts_for(
        [
            (1, "LongTermDebt", "2020-03-31", 400e6, "2020-05-01"),
            (
                1,
                "DebtCurrent",
                "2020-06-30",
                50e6,
                "2020-08-01",
            ),  # newest period: current part only
            (2, "LongTermDebt", "2018-03-31", 900e6, "2018-05-01"),  # stale balance sheet
            (2, "DebtCurrent", "2020-06-30", 10e6, "2020-08-01"),
        ]
    )
    d = universe.total_debt_as_of(universe.debt_facts(facts), ts("2020-09-30 21:00"))
    assert d.loc[1, "total_debt"] == 400e6
    assert 2 not in d.index


def test_universe_ranks_and_drops_issuers_that_stop_filing():
    spec = [(1, "LongTermDebt", "2019-12-31", 900e6, "2020-02-01")]  # files once, then stops
    for q_end, filed in [
        ("2019-12-31", "2020-02-01"),
        ("2020-12-31", "2021-02-01"),
        ("2021-12-31", "2022-02-01"),
    ]:
        spec.append((2, "LongTermDebt", q_end, 500e6, filed))
    decisions = calendar.decision_times("2020-03-01", "2021-12-31")
    uni, stats = universe.build(facts_for(spec), decisions, n=2)
    at = lambda t: set(universe.universe_as_of(uni, ts(t))["cik"])  # noqa: E731
    assert at("2020-04-15") == {1, 2}
    assert universe.universe_as_of(uni, ts("2020-04-15")).set_index("cik")["rank"][1] == 1
    # Issuer 1's last balance sheet is 2019-12-31: in until it is 15 months old, then out,
    # but it stays in the earlier history.
    assert at("2021-03-15") == {1, 2}
    assert at("2021-04-15") == {2}
    assert 1 in set(uni["cik"])
    assert stats["months_size_cut_may_bind"] == (uni.groupby("decision_at").size() < 2).sum()


# ---- store and parsers ----


def test_store_rejects_missing_columns_and_null_available_at():
    with pytest.raises(ValueError, match="missing"):
        store.write_table("universe", pd.DataFrame({"cik": [1]}))
    df = pd.DataFrame(
        {
            "series_id": ["X"],
            "obs_date": [pd.Timestamp("2020-01-01")],
            "value": [1.0],
            AVAILABLE_AT: [pd.NaT],
        }
    )
    with pytest.raises(ValueError, match="null available_at"):
        store.write_table("macro_series", df)


def test_fred_parse_skips_missing_values(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text("observation_date,DBAA\n2024-08-29,5.5\n2024-08-30,.\n")
    df = fred.parse(p, "DBAA")
    assert len(df) == 1 and df[AVAILABLE_AT].iloc[0] == pd.Timestamp("2024-08-30 13:00", tz="UTC")


def test_prices_parse_stamps_close_time(tmp_path):
    p = tmp_path / "x.json"
    t0 = int(pd.Timestamp("2024-01-02 14:30", tz="UTC").timestamp())
    p.write_text(
        json.dumps(
            {
                "chart": {
                    "result": [
                        {
                            "timestamp": [t0],
                            "indicators": {
                                "quote": [{"close": [10.0], "volume": [5]}],
                                "adjclose": [{"adjclose": [9.5]}],
                            },
                        }
                    ]
                }
            }
        )
    )
    df = prices.parse(p, "ABC", ts("2024-06-01"))
    assert df["date"].iloc[0] == pd.Timestamp("2024-01-02")
    assert df[AVAILABLE_AT].iloc[0] == pd.Timestamp("2024-01-02 21:00", tz="UTC")
    assert df["close_raw"].iloc[0] == 10.0  # no splits: as traded


def test_close_raw_undoes_later_splits_only(tmp_path):
    days = ["2020-08-27", "2020-08-28", "2020-08-31"]
    t = [int(pd.Timestamp(d + " 14:30", tz="UTC").timestamp()) for d in days]
    ex = int(pd.Timestamp("2020-08-31 13:30", tz="UTC").timestamp())
    r = {
        "timestamp": t,
        "indicators": {
            "quote": [{"close": [125.0, 124.8, 129.0], "volume": [1, 1, 1]}],
            "adjclose": [{"adjclose": [121.0, 120.9, 125.0]}],
        },
        "events": {"splits": {str(ex): {"date": ex, "numerator": 4.0, "denominator": 1.0}}},
    }
    p = tmp_path / "x.json"
    p.write_text(json.dumps({"chart": {"result": [r]}}))
    df = prices.parse(p, "ABC", ts("2024-06-01"))
    # Before the ex-date the as-traded price was 4x the split-adjusted one; from it on, equal.
    assert df["close_raw"].tolist() == [500.0, 499.2, 129.0]


# ---- issuer CUSIP -> CIK ----


def test_cusip_shared_by_two_ciks_is_dropped():
    names = pd.DataFrame(
        {"issuer_cusip": ["111111", "222222"], "name": ["ALPHA CORP", "BETA INC"], "n": [10, 10]}
    )
    ciks = pd.DataFrame({"cik": [1, 2, 3], "name": ["ALPHA INC", "ALPHA CORP /NEW/", "BETA"]})
    m = cusip_map.build(names, ciks, {"111111", "222222"})
    assert m["issuer_cusip"].tolist() == ["222222"] and m["cik"].tolist() == [3]


def test_former_names_dropped_before_13f_period(tmp_path):
    sub = {
        "name": "NEWCO INC",
        "formerNames": [
            {
                "name": "OLDCO INC",
                "from": "1995-01-01T00:00:00.000Z",
                "to": "1998-01-01T00:00:00.000Z",
            },
            {
                "name": "MIDCO INC",
                "from": "2001-01-01T00:00:00.000Z",
                "to": "2016-01-01T00:00:00.000Z",
            },
        ],
    }
    (tmp_path / "42.json").write_text(json.dumps(sub))
    assert set(cusip_map.cik_names(tmp_path)["name"]) == {"NEWCO INC", "MIDCO INC"}


def test_name_normalization():
    assert cusip_map.norm("ALPHA PETROLEUM CORP /DE/") == "ALPHA PETROLEUM"
    assert cusip_map.norm("ALPHA & BETA Co") == cusip_map.norm("ALPHA AND BETA CO")
    assert cusip_map.norm("GAMMA INTL MACHS") != cusip_map.norm("GM")
    # Share-class descriptors that 13F filers append are cut off.
    raws = [
        "ALPHA ORD",
        "ALPHA INCORPORATED COMMON STOCK USD0.05",
        "Alpha Inc Com.Stk. USD0.05",
        "ALPHA INC CL A",
        "ALPHA CORP-W/I",
        "ALPHA INC NPV",
        "ALPHA INC CAPITAL STOCK",
    ]
    for raw in raws:
        assert cusip_map.norm(raw) == "ALPHA", raw


def test_cusip_map_vote_ignores_stray_names_and_drops_unclear_cusips():
    names = pd.DataFrame(
        {
            "issuer_cusip": ["000001", "000001", "000002", "000002", "000003", "000003"],
            "name": [
                "ALPHA CORP",
                "DELTA INC",
                "BETA INC",
                "EPSILON INC",
                "ZETA FUNDING",
                "ALPHA CORP",
            ],
            "n": [990, 10, 50, 50, 500, 2],
        }
    )
    ciks = pd.DataFrame(
        {"cik": [1, 2, 3, 4], "name": ["Alpha Corp", "DELTA, INC.", "Beta Inc", "Epsilon Inc"]}
    )
    m = cusip_map.build(names, ciks, {"000001", "000002", "000003"})
    # 000001: stray name outvoted. 000002: tie, dropped. 000003: a subsidiary reported under its
    # own unmatched name must not go to the parent named in 2 stray reports.
    assert m.set_index("issuer_cusip")["cik"].to_dict() == {"000001": 1}
