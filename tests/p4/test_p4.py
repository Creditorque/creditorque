"""p4 contracts (Design 05 §10): quote verification, bitemporal queries, section split,
issuer and event rules (ADR-0013), and the LLM cache."""

import pandas as pd
import pytest

from common import llm
from p4_knowledge_layer import extract, issuers, sections, store

# Quote verification (L09 §3) -------------------------------------------------------------
TEXT = "We had $1.2 billion of\nsenior  notes due 2025. Management’s target is “3.0x”."


def test_quote_whitespace_and_marks_pass():
    s = extract.find_quote("$1.2 billion of senior notes", TEXT)
    assert s and TEXT[s[0] : s[1]] == "$1.2 billion of\nsenior  notes"
    assert extract.find_quote('Management\'s target is "3.0x"', TEXT)


def test_quote_paraphrase_and_changed_number_fail():
    assert extract.find_quote("senior notes of $1.2bn", TEXT) is None
    assert extract.find_quote("$1.3 billion of senior notes", TEXT) is None
    assert extract.find_quote("", TEXT) is None


def test_quote_word_limit():
    long = " ".join(["word"] * 26)
    assert extract.find_quote(long, long) is None


def test_value_in_quote():
    assert extract.value_in_quote(1200.0, "$1.2 billion of notes")
    assert extract.value_in_quote(6040.0, "Long-Term Debt | 6,040,000")  # thousands
    assert extract.value_in_quote(913.093, "Current Portion | 913,093")
    assert extract.value_in_quote(729.792, "Notes due 2039 $ 729,792,000")  # whole dollars
    assert extract.value_in_quote(4121.47, "notes due 2023 $ 4,121,470,000")
    assert extract.value_in_quote(None, "anything")
    assert not extract.value_in_quote(6300.0, "$6.1 billion to $6.5 billion")  # a midpoint
    assert not extract.value_in_quote(15.0, "$150 million")


def test_verify_counts_dropped_and_offsets():
    out = {"metrics": [{"name": "cash", "value": 1, "unit": "USD_millions",
                        "period_end": None, "quote": "senior notes due 2025"},
                       {"name": "cash", "value": 2, "unit": "USD_millions",
                        "period_end": None, "quote": "not in the text"}],
           "debt_instruments": [], "commitments": [], "events": []}  # fmt: skip
    kept, dropped = extract.verify(out, TEXT, offset=100)
    assert dropped == 1 and len(kept) == 1
    assert kept[0]["char_start"] >= 100


# Bitemporal store (L08 §4) ---------------------------------------------------------------
def _fact(fid, value, recorded, supersedes=None):
    return {"fact_id": fid, "subject": "1", "predicate": "net_leverage", "object": None,
            "value": value, "unit": "ratio", "valid_from": pd.Timestamp("2023-12-31"),
            "valid_to": pd.Timestamp("2024-01-01"),
            "recorded_at": pd.Timestamp(recorded, tz="UTC"), "doc_id": fid, "char_start": 0,
            "char_end": 1, "quote": "q", "extractor": "t", "template_version": "1",
            "call_id": "c", "supersedes": supersedes}  # fmt: skip


@pytest.fixture
def facts(tmp_path, monkeypatch):
    monkeypatch.setenv("CREDIT_LAB_DATA", str(tmp_path))
    df = pd.DataFrame([_fact("A", 3.8, "2024-02-20"), _fact("B", 4.3, "2024-08-05", "A")])
    assert store.append_facts(df) == 2
    assert store.append_facts(df) == 0  # append-only, idempotent
    return store.read_facts()


def test_restatement_before_and_after(facts):
    assert store.facts_known_at(facts, "2024-06-01")["value"].tolist() == [3.8]
    assert store.facts_known_at(facts, "2024-09-01")["value"].tolist() == [4.3]
    assert store.facts_known_at(facts, "2024-01-01").empty


def test_valid_time(facts):
    assert len(store.facts_true_at(facts, "2023-12-31", known_at="2024-09-01")) == 1
    assert store.facts_true_at(facts, "2024-01-01", known_at="2024-09-01").empty


# Sections ---------------------------------------------------------------------------------
def test_html_to_text_hides_and_rows():
    raw = ('<div style="display: none"><p>hidden</p></div><p>Seen</p>'
           "<table><tr><td><p>Debt</p></td><td>1,200</td></tr></table>")  # fmt: skip
    t = sections.html_to_text(raw)
    assert "hidden" not in t and "Seen" in t
    assert "Debt | 1,200" in t  # one table row is one line


def test_split_skips_toc_and_ends_at_next_note():
    body = "Prose about cash and the revolver. " * 40
    text = "\n".join([
        "Liquidity and Capital Resources", "Item 7A", "(8) Long-Term Debt:",
        "Liquidity and Capital Resources", body, "Critical Accounting Policies", "x",
        "(8) Long-Term Debt:", body, "(1) Represents borrowings, a footnote", body,
        "(9) Leases", "lease text",
    ])  # fmt: skip
    found, missing = sections.split(text, "10-K")
    got = {s.name: s.text for s in found}
    assert not missing
    assert body.strip() in got["liquidity"] and "Critical" not in got["liquidity"]
    assert "footnote" in got["debt_note"] and "Leases" not in got["debt_note"]


def test_split_liquidity_fallback_heading():
    body = "Prose about cash and the revolver. " * 40
    text = "\n".join(["Liquidity", body, "Critical Accounting Estimates", "x"])
    found, _ = sections.split(text, "10-Q")
    assert found[0].name == "liquidity" and "Critical" not in found[0].text


def test_split_8k_is_one_section_or_none():
    text = "Item 1.01 Entry into a Material Definitive Agreement. " * 20
    found, missing = sections.split(text, "8-K")
    assert [s.name for s in found] == ["8k_items"] and found[0].start == 0 and not missing
    assert sections.split("Item 9.01 Exhibits.", "8-K") == ([], ["8k_items"])


# Issuer and event rules (ADR-0013) ---------------------------------------------------------
def _universe():
    rows = [(1, 48, 10, 100.0), (2, 48, 11, 100.0), (3, 48, 12, 50.0), (4, 13, 13, 40.0),
            (5, 13, 14, 30.0), (6, 28, 5, 500.0)]  # fmt: skip
    u = pd.DataFrame([{"decision_at": pd.Timestamp("2019-06-28"), "cik": c, "rank": r,
                       "total_debt": d} for c, _, r, d in rows])  # fmt: skip
    m = pd.DataFrame([{"cik": c, "name": f"n{c}", "sic": s * 100} for c, s, _, _ in rows])
    return u, m


def test_select_drops_subsidiary_and_other_sectors():
    sel = issuers.select_issuers(*_universe())
    assert sel["cik"].tolist() == [1, 3, 4, 5]  # 2 has its parent's debt; 6 is not in scope


def test_replay_event_rule_and_control():
    sel = issuers.select_issuers(*_universe())
    ts = lambda d: pd.Timestamp(d, tz="UTC")  # noqa: E731
    filings = pd.DataFrame([
        # Before the window, wrong form, wrong item: none count.
        {"cik": 3, "form": "8-K", "items": "1.03", "filed": pd.Timestamp("2019-06-01")},
        {"cik": 1, "form": "EFFECT", "items": "1.03", "filed": pd.Timestamp("2019-08-01")},
        {"cik": 4, "form": "8-K", "items": "2.03,1.031", "filed": pd.Timestamp("2019-08-01")},
        {"cik": 5, "form": "8-K", "items": "1.01,1.03", "filed": pd.Timestamp("2020-04-15")},
    ])  # fmt: skip
    filings["available_at"] = filings["filed"].map(lambda d: ts(d))
    filings["accn"] = [f"a{i}" for i in range(len(filings))]
    ev = issuers.replay_event(sel, filings)
    assert ev["cik"] == 5 and ev["control_cik"] == 4


# LLM cache ---------------------------------------------------------------------------------
def test_llm_cache_hit_skips_call(tmp_path, monkeypatch):
    monkeypatch.setenv("CREDIT_LAB_DATA", str(tmp_path))
    calls = []

    def fake(system, prompt, schema, model):
        calls.append(prompt)
        return {"structured_output": {"x": 1}, "modelUsage": {"m": {}}, "total_cost_usd": 0}

    monkeypatch.setattr(llm, "_run_cli", fake)
    a = llm.call("t", "1", "s", "p", {"type": "object"}, "ref")
    b = llm.call("t", "1", "s", "p", {"type": "object"}, "ref")
    c = llm.call("t", "2", "s", "p", {"type": "object"}, "ref")  # new version, new call
    assert a.ok and not a.cached and b.cached and not c.cached and len(calls) == 2


def test_llm_failure_retried_once_then_recorded(tmp_path, monkeypatch):
    monkeypatch.setenv("CREDIT_LAB_DATA", str(tmp_path))
    n = []

    def bad(system, prompt, schema, model):
        n.append(prompt)
        raise RuntimeError("boom")

    monkeypatch.setattr(llm, "_run_cli", bad)
    r = llm.call("t", "1", "s", "p", {}, "ref")
    assert not r.ok and len(n) == 2 and "boom" in n[1]
    assert llm.call("t", "1", "s", "p", {}, "ref").cached  # failure cached, not re-sent


# Precision sample (ADR-0014) ---------------------------------------------------------------


def test_wilson_known_values_and_bounds():
    from p4_knowledge_layer import precision

    lo, hi = precision.wilson(28, 30)  # L09 §4 worked example
    assert round(lo, 3) == 0.787 and round(hi, 3) == 0.982
    lo, hi = precision.wilson(30, 30)
    assert hi == pytest.approx(1.0) and round(lo, 3) == 0.886
    assert precision.wilson(0, 0) == (0.0, 1.0)


def test_draw_excludes_pilot_and_caps_per_kind():
    from p4_knowledge_layer import precision

    items = pd.DataFrame({"kind": ["metrics"] * 50 + ["events"] * 5,
                          "cik": [1] * 10 + [2] * 40 + [2] * 5})  # fmt: skip
    s = precision.draw(items, {1}, per_kind=30)
    assert (s["cik"] != 1).all() and s["kind"].value_counts().to_dict() == {
        "metrics": 30,
        "events": 5,
    }
    assert s.equals(precision.draw(items, {1}, per_kind=30))  # fixed seed


def test_combine_and_score_disagreement_is_unclear():
    from p4_knowledge_layer import precision

    sheet = pd.DataFrame({"n": [1, 2, 3, 4], "kind": ["metrics"] * 4})
    a = pd.DataFrame({"n": [1, 2, 3, 4], "label": ["correct", "wrong", "correct", "Correct"]})
    b = pd.DataFrame({"n": [1, 2, 3, 4], "label": ["correct", "wrong", "wrong", "correct"]})
    agreed, agreement = precision.combine(sheet, a, b)
    assert agreement == 0.75 and list(agreed["label"]) == ["correct", "wrong", "unclear", "correct"]
    row = precision.score(agreed).set_index("kind").loc["metrics"]
    assert (row["labelled"], row["correct"], row["unclear"]) == (3, 2, 1)
    with pytest.raises(ValueError):
        precision.combine(sheet, a.assign(label="maybe"), b)


# Entity resolution, theses and alerts (ADR-0015) -------------------------------------------
def _f(fid, pred, value, period, recorded, doc="d1", subject="7", valid_to=None, unit=None):
    vf = pd.Timestamp(period)
    vt = pd.Timestamp(valid_to) if valid_to else vf + pd.Timedelta(days=1)
    return {"fact_id": fid, "subject": subject, "predicate": pred, "object": None, "value": value,
            "unit": unit or "USD_millions", "valid_from": vf, "valid_to": vt,
            "recorded_at": pd.Timestamp(recorded, tz="UTC"), "doc_id": doc, "char_start": 0,
            "char_end": 1, "quote": "q", "extractor": "t", "template_version": "3",
            "call_id": "c", "supersedes": None}  # fmt: skip


def test_resolve_merges_same_metric_and_flags_contradiction():
    from p4_knowledge_layer import resolve

    df = resolve.resolve(pd.DataFrame([
        _f("a", "cash", 100.0, "2019-06-30", "2019-08-01", "d1"),
        _f("b", "cash", 101.0, "2019-06-30", "2019-08-01", "d1"),  # same figure, other section
        _f("c", "cash", 130.0, "2019-06-30", "2019-11-01", "d2"),  # a later filing disagrees
        _f("d", "outstanding", 500.0, "2019-06-30", "2019-08-01", subject="7:debt:5.0:2025"),
        _f("e", "outstanding", 500.0, "2019-06-30", "2019-11-01", subject="7:debt:5.0:2025"),
        _f("g", "outstanding", 90.0, "2019-06-30", "2019-08-01", subject="7:debt:None:None"),
        _f("h", "outstanding", 90.0, "2019-06-30", "2019-11-01", subject="7:debt:None:None"),
    ]))  # fmt: skip
    s = resolve.summary(df).set_index("kind")
    assert s.loc["debt_instruments", "entities"] == 3  # no terms: not merged
    assert s.loc["metrics", "entities"] == 1 and s.loc["metrics", "contradictions"] == 1
    m = resolve.metric_entities(df).iloc[0]
    assert m["value"] == 130.0 and m["n_docs"] == 2  # the later filing's value


def test_premise_parse_rejects_code_and_evaluates():
    from p4_knowledge_layer import theses

    assert theses.evaluate("cash + revolver_availability >= debt_maturing_next_12m",
                           {"cash": 1, "revolver_availability": 2,
                            "debt_maturing_next_12m": 4}) is False  # fmt: skip
    assert theses.evaluate("net_leverage <= 6.0", {}) is None
    for bad in ("__import__('os')", "a >= b >= c", "a * 2 >= b", "a == 'x'"):
        with pytest.raises(ValueError):
            theses.parse(bad)
    assert theses.load().premises  # the committed thesis parses


def test_premise_uses_one_period_and_ignores_stale():
    from p4_knowledge_layer import resolve, theses

    df = resolve.resolve(pd.DataFrame([
        _f("a", "cash", 10.0, "2019-09-30", "2019-11-01"),
        _f("b", "revolver_availability", 5.0, "2019-06-30", "2019-08-01"),  # other period
        _f("c", "debt_maturing_next_12m", 50.0, "2019-09-30", "2019-11-01"),
        _f("d", "revolver_availability", 5.0, "2019-09-30", "2019-11-01"),
    ]))  # fmt: skip
    m, test = resolve.metric_entities(df), "cash + revolver_availability >= debt_maturing_next_12m"
    t = pd.Timestamp("2019-12-01", tz="UTC")
    ok, period, vals, ids = theses.premise_at(test, m, t, 200)
    assert ok is False and period == pd.Timestamp("2019-09-30") and vals["cash"] == 10.0
    assert theses.premise_at(test, m, pd.Timestamp("2020-06-01", tz="UTC"), 200)[0] is None


def test_alerts_fire_once_and_only_on_known_facts():
    from p4_knowledge_layer import alerts, resolve, theses

    th = theses.Thesis("t", "positive", [{"id": "liq", "test": "cash >= debt_maturing_next_12m"}],
                       ["default_or_bankruptcy"], 200)  # fmt: skip
    df = resolve.resolve(pd.DataFrame([
        _f("a", "cash", 100.0, "2019-06-30", "2019-08-01", "d1"),
        _f("b", "debt_maturing_next_12m", 50.0, "2019-06-30", "2019-08-01", "d1"),
        _f("c", "cash", 10.0, "2019-09-30", "2019-11-01", "d2"),  # breach known at d2
        _f("d", "debt_maturing_next_12m", 50.0, "2019-09-30", "2019-11-01", "d2"),
        _f("e", "cash", 9.0, "2019-12-31", "2020-02-01", "d3"),  # still false: no second alert
        _f("f", "debt_maturing_next_12m", 50.0, "2019-12-31", "2020-02-01", "d3"),
        _f("g", "event:default_or_bankruptcy", None, "2020-01-20", "2020-02-01", "d3"),
        _f("h", "event:default_or_bankruptcy", None, "2020-03-01", "2020-04-01", "d4"),
    ]))  # fmt: skip
    al = alerts.run_issuer(df, 7, th, "2020-03-15")  # d4 is after the replay date
    assert al["rule"].tolist() == ["premise_breach", "falsifier"]
    assert al["fired_at"].dt.strftime("%Y-%m-%d").tolist() == ["2019-11-01", "2020-02-01"]
    assert al.iloc[0]["doc_ids"] == ["d2"]


def test_commitment_at_risk():
    from p4_knowledge_layer import alerts, resolve, theses

    th = theses.Thesis("t", "positive", [], [], 200)
    df = resolve.resolve(pd.DataFrame([
        _f("a", "commits_to", 3.0, "2019-06-30", "2019-08-01", valid_to="2020-03-31",
           unit="net_leverage"),
        _f("b", "net_leverage", 3.2, "2019-06-30", "2019-08-01", unit="ratio"),  # within 10 %
        _f("c", "net_leverage", 3.6, "2019-09-30", "2019-11-01", unit="ratio"),  # 20 % over
        _f("d", "net_leverage", 3.9, "2019-12-31", "2020-02-01", unit="ratio"),
    ]))  # fmt: skip
    al = alerts.run_issuer(df, 7, th, "2020-06-01")
    assert al["rule"].tolist() == ["commitment_at_risk"]
    assert str(al.iloc[0]["fired_at"].date()) == "2019-11-01"


def test_falsifier_found_twice_in_one_filing_fires_once():
    from p4_knowledge_layer import alerts, resolve, theses

    th = theses.Thesis("t", "positive", [], ["covenant_amendment"], 200)
    df = resolve.resolve(pd.DataFrame([
        _f("a", "event:covenant_amendment", None, "2019-10-01", "2019-11-01", "d1"),
        _f("b", "event:covenant_amendment", None, "2019-10-01", "2019-11-01", "d1"),  # 2nd section
    ]))  # fmt: skip
    assert alerts.run_issuer(df, 7, th, "2020-01-01")["rule"].tolist() == ["falsifier"]


def test_confound_amendment_proxy_counts_dated_sentences_once():
    from p4_knowledge_layer import confound, resolve

    old = "The credit agreement, as amended on May 11, 2017, requires a leverage ratio."
    new = "On March 15, 2019, we entered into an amendment to the revolving credit facility."
    other = "Revenue grew on higher subscriber counts."
    assert confound.amendment_sentences(f"{other} {old}") == [old]
    lo, hi = pd.Timestamp("2018-01-01"), pd.Timestamp("2020-01-01")
    assert not confound.dated_between(old, lo, hi) and confound.dated_between(new, lo, hi)
    df = resolve.resolve(pd.DataFrame([
        _f("a", "event:covenant_amendment", None, "2019-03-15", "2019-05-01", "d1"),
    ]))  # fmt: skip
    t = confound.scan({7: [f"{old} {new}", old]}, df, lo, hi).iloc[0]  # old retold: counted once
    assert (t["amend_sentences"], t["amend_sentences_in_window"]) == (2, 1)
    assert t["covenant_amendment_facts"] == 1


def test_mask_names_tickers_abbreviations_and_years():
    from p4_knowledge_layer import mask

    text = (
        "Common Stock | ACME | The Nasdaq Stock Market LLC\n"
        'Acme Widgets Holdings, LLC ("AWH"), a subsidiary of ACME WIDGETS, INC., amended its '
        'Credit Agreement (the "Amendment") on March 15, 2019; notes due 2024 total $2,019 '
        "million, 1.5 times 2019.5 is not a year."
    )
    m = mask.build(["Acme Widgets Holdings Inc", "Acme Widgets Corp"], [text])
    assert m.words == ["Widgets", "Acme"] and m.symbols == {"ACME"} and m.defined == {"AWH"}
    out = m(text)
    assert m.residual(out) == 0
    assert "Amendment" in out and "Credit Agreement" in out  # generic defined terms stay
    assert "March 15, 2031" in out and "due 2036" in out and "$2,019" in out and "2019.5" in out


def test_mask_unshift_item_restores_real_calendar():
    from p4_knowledge_layer import mask

    it = {"kind": "events", "date": "2031-03-15", "maturity_year": 2036, "period_end": None}
    back = mask.unshift_item(it)
    assert back["date"] == "2019-03-15" and back["maturity_year"] == 2024
    assert back["period_end"] is None and it["date"] == "2031-03-15"  # input not changed
    assert mask.unshift_item({"date": "2032-02-29"})["date"] == "2020-02-29"  # shift keeps leap


@pytest.mark.parametrize("text, want", [
    ("On March 15, 2019, the Company", "On March 15, 2031, the Company"),
    ("in 2018, 2019 and 2020", "in 2030, 2031 and 2032"),
    ("December 31,2019", "December 31,2031"),
    ("notes due 2055.", "notes due 2067."),
    ("$2,019,000 and 2019,000 and 1.2019", "$2,019,000 and 2019,000 and 1.2019"),
])  # fmt: skip
def test_mask_year_shift_edges(text, want):
    from p4_knowledge_layer import mask

    assert mask.shift_years(text) == want


# ADR-0017: falsifier dating -------------------------------------------------------------------
def _ev(fid, period, recorded, doc, form, stated, pred="event:covenant_amendment"):
    return {**_f(fid, pred, None, period, recorded, doc), "form": form, "date_stated": stated}


def test_falsifier_older_than_max_age_does_not_fire():
    from p4_knowledge_layer import alerts, resolve, theses

    th = theses.Thesis("t", "positive", [], ["covenant_amendment"], 200)
    t = "2020-01-01"
    for days, fires in ((250, False), (150, True)):
        when = str((pd.Timestamp(t) - pd.Timedelta(days=days)).date())
        df = resolve.resolve(pd.DataFrame([_f("a", "event:covenant_amendment", None, when, t)]))
        assert (len(alerts.run_issuer(df, 7, th, "2020-02-01")) == 1) is fires


def test_undated_periodic_event_refires_under_v1_not_v2():
    from p4_knowledge_layer import alerts, resolve, theses

    # The same old amendment retold without a date in two 10-Qs: the period-end fallback gives
    # it a new date each quarter. An 8-K event without a date keeps its report date.
    df = resolve.resolve(pd.DataFrame([
        _ev("a", "2019-06-30", "2019-08-01", "q2", "10-Q", False),
        _ev("b", "2019-09-30", "2019-11-01", "q3", "10-Q", False),
        _ev("c", "2019-10-15", "2019-11-01", "q3", "10-Q", True),  # stated date: news
        _ev("d", "2019-12-02", "2019-12-03", "k8", "8-K", False),
    ]))  # fmt: skip
    v1 = theses.Thesis("t", "positive", [], ["covenant_amendment"], 200)
    v2 = theses.Thesis("t", "positive", [], ["covenant_amendment"], 200, ("10-Q", "10-K"))
    assert len(alerts.run_issuer(df, 7, v1, "2020-06-01")) == 4
    al = alerts.run_issuer(df, 7, v2, "2020-06-01")
    assert sorted(x[0] for x in al["fact_ids"]) == ["c", "d"]
    assert theses.load("standard_v2").require_stated_date_in == ("10-Q", "10-K")
    assert theses.load().require_stated_date_in == ()  # ADR-0015's thesis unchanged


def test_alerts_prefix_property():
    from p4_knowledge_layer import alerts, resolve, theses

    # Point in time: the alerts up to t1 are the alerts up to a later t2, cut at t1.
    th = theses.Thesis("t", "positive", [{"id": "liq", "test": "cash >= debt_maturing_next_12m"}],
                       ["default_or_bankruptcy", "covenant_amendment"], 200)  # fmt: skip
    rows = []
    for i, (q, rec) in enumerate(
        [
            ("2019-03-31", "2019-05-01"),
            ("2019-06-30", "2019-08-01"),
            ("2019-09-30", "2019-11-01"),
            ("2019-12-31", "2020-02-01"),
        ]
    ):
        rows += [_f(f"c{i}", "cash", [100, 10, 120, 9][i], q, rec, f"d{i}"),
                 _f(f"m{i}", "debt_maturing_next_12m", 50.0, q, rec, f"d{i}"),
                 _f(f"e{i}", "event:covenant_amendment", None, q, rec, f"d{i}")]  # fmt: skip
    df = resolve.resolve(pd.DataFrame(rows))
    full = alerts.run_issuer(df, 7, th, "2020-06-01")
    assert len(full) > 3
    for t1 in ("2019-05-01", "2019-08-02", "2019-11-01", "2020-01-01"):
        cut = full[full["fired_at"] < pd.Timestamp(t1, tz="UTC")].reset_index(drop=True)
        assert alerts.run_issuer(df, 7, th, t1).to_dict("records") == cut.to_dict("records")


def test_date_provenance_joins_on_span():
    from p4_knowledge_layer import replay

    items = pd.DataFrame([
        {"kind": "events", "accn": "q3", "type": "covenant_amendment", "date": None,
         "char_start": 0, "char_end": 1, "form": "10-Q"},
        {"kind": "metrics", "accn": "k8", "type": None, "date": None, "char_start": 0,
         "char_end": 1, "form": "8-K"},
    ])  # fmt: skip
    facts = pd.DataFrame(
        [
            _f("a", "event:covenant_amendment", None, "2019-09-30", "2019-11-01", "q3"),
            _f("b", "cash", 1.0, "2019-09-30", "2019-11-01", "k8"),
        ]
    )
    out = replay.date_provenance(facts, items).set_index("fact_id")
    assert out.loc["a", "form"] == "10-Q" and not out.loc["a", "date_stated"]
    assert out.loc["b", "form"] == "8-K" and out.loc["b", "date_stated"]
    with pytest.raises(ValueError):
        replay.date_provenance(facts.assign(char_end=2), items)


def test_directed_amendment_fires_only_on_distress():
    from p4_knowledge_layer import alerts, resolve, theses

    # ADR-0018: a covenant amendment counts only with a listed direction label; a default
    # counts whatever its label.
    rows = [
        _ev("a", "2019-10-01", "2019-10-02", "k1", "8-K", True),
        _ev("b", "2019-10-05", "2019-10-06", "k2", "8-K", True),
        _ev("c", "2019-10-09", "2019-10-10", "k3", "8-K", True),
        _ev("d", "2019-10-12", "2019-10-13", "k4", "8-K", True, "event:default_or_bankruptcy"),
    ]
    df = pd.DataFrame(rows).assign(direction=["distress", "routine", "unclear", None])
    df = resolve.resolve(df)
    th = theses.load("standard_v3")
    assert th.require_direction == {"covenant_amendment": ["distress"]}
    assert th.require_stated_date_in == ("10-Q", "10-K")
    th = theses.Thesis("t", "positive", [], th.falsifiers, 200, (), th.require_direction)
    al = alerts.run_issuer(df, 7, th, "2020-01-01")
    assert sorted(x[0] for x in al["fact_ids"]) == ["a", "d"]
    wide = theses.Thesis("t", "positive", [], th.falsifiers, 200, (),
                         {"covenant_amendment": ["distress", "unclear"]})  # fmt: skip
    assert len(alerts.run_issuer(df, 7, wide, "2020-01-01")) == 3
    assert theses.load("standard_v2").require_direction == {}  # v2 unchanged


def test_direction_attach_and_pilot_exclusion():
    from p4_knowledge_layer import direction

    items = pd.DataFrame({
        "kind": "events", "type": ["covenant_amendment"] * 3 + ["refinancing"],
        "accn": ["x", "x", "y", "y"], "char_start": [0, 50, 0, 9], "char_end": [10, 60, 10, 19],
        "cik": [1, 1, 2, 3], "form": "8-K",
    })  # fmt: skip
    a = direction.amendments(items)
    assert len(a) == 3 and set(a["predicate"]) == {"event:covenant_amendment"}
    assert set(direction.pilot_rows(a, [1])["cik"]) == {2}  # event and control never piloted
    lab = a[direction.SPAN].assign(direction=["distress", "routine", "unclear"])
    facts = a[direction.SPAN].assign(fact_id=["f1", "f2", "f3"])
    facts = pd.concat(
        [
            facts,
            pd.DataFrame(
                [
                    {
                        "doc_id": "y",
                        "char_start": 9,
                        "char_end": 19,
                        "predicate": "event:refinancing",
                        "fact_id": "f4",
                    }
                ]
            ),
        ]
    )
    out = direction.attach(facts, lab).set_index("fact_id")["direction"]
    assert out[["f1", "f2", "f3"]].tolist() == ["distress", "routine", "unclear"]
    assert pd.isna(out["f4"])  # not an amendment: no label needed
    with pytest.raises(ValueError):
        direction.attach(facts, lab.iloc[:2])
    with pytest.raises(ValueError):
        direction.attach(facts, lab.assign(direction="failed"))


def test_direction_excerpt_is_masked():
    from p4_knowledge_layer import direction, mask

    text = "Zephyrco Holdings entered into the Third Amendment in 2019 to waive the leverage test."
    m = mask.Masker(["Zephyrco"], {"ZPH"})
    a = text.index("Third")
    ex = direction.excerpt(text, a, a + len("Third Amendment"), m)
    assert "Zephyrco" not in ex and ">>> Third Amendment <<<" in ex and "2031" in ex


def test_direction_classify_failed_call_is_counted_not_guessed(monkeypatch):
    from p4_knowledge_layer import direction

    rows = pd.DataFrame({"doc_id": ["x", "y"], "accn": ["x", "y"], "char_start": [0, 5],
                         "char_end": [4, 9], "predicate": "event:covenant_amendment",
                         "cik": [1, 2], "form": "8-K"})  # fmt: skip
    outs = iter([llm.Result("k1", True, {"direction": "distress", "reason": "waiver"}, None,
                            False, 1.0),
                 llm.Result("k2", False, None, "timeout", False, 1.0)])  # fmt: skip
    monkeypatch.setattr(direction.llm, "load_cache", lambda task: {})
    monkeypatch.setattr(direction.llm, "call", lambda *a, **k: next(outs))
    lab = direction.classify(rows, ["e1", "e2"], workers=1)
    assert lab["direction"].tolist() == ["distress", "failed"]
    assert set(lab.columns) >= set(direction.SPAN) and "excerpt" not in lab.columns


# Stronger masking (ADR-0019) ----------------------------------------------------------------
def test_generic_words_need_min_issuers():
    from p4_knowledge_layer import strongmask as S

    texts = {i: [f"The Credit Agreement with Lender{i % 2}."] for i in range(4)}
    assert S.generic_words(texts, min_issuers=3) == {"The", "Credit", "Agreement"}
    assert "Lender0" in S.generic_words(texts, min_issuers=2)


def test_strong_masks_rare_names_consistently_and_keeps_placeholders():
    from p4_knowledge_layer import strongmask as S

    gen = {"The", "Credit", "Agreement", "On"}
    ex = ("The Credit Agreement with Zorbank and Quill Rig; Zorbank waived. Issuer (TICKR) "
          "ir@issuer.example 555-123-4567")  # fmt: skip
    out = S.strong(ex, gen, 1)
    assert out.count("Name1") == 2 and "Name2 Name3" in out  # Zorbank twice; Quill, Rig
    assert "Issuer" in out and "TICKR" in out and "[contact]" in out and "555" not in out
    assert S.residual(out, gen) == 0 and S.residual(ex, gen) > 0


def test_strong_ladder_amounts_then_dates_and_ratios_stay():
    from p4_knowledge_layer import strongmask as S

    gen = {"On", "January"}
    ex = (
        "On January 25, 2030 the ratio rose from 5.00 to 5.25 and $275 million was drawn at 4.375%."
    )
    one, two, three = (S.strong(ex, gen, k) for k in (1, 2, 3))
    assert "$275 million" in one and "January 25, 2030" in two
    assert "[amount]" in two and "[month] 2030" in three
    assert all("5.00 to 5.25" in x and "4.375%" in x for x in (one, two, three))
    with pytest.raises(ValueError):
        S.strong(ex, gen, 4)


def test_label_agreement_counts_same_and_changed(monkeypatch, tmp_path):
    from p4_knowledge_layer import direction, replay

    base = {"doc_id": ["a", "b", "c"], "char_start": [0, 1, 2], "char_end": [1, 2, 3],
            "predicate": "event:covenant_amendment", "cik": [7, 7, 8]}  # fmt: skip
    for name, d in (("x", ["distress", "routine", "distress"]),
                    ("y", ["unclear", "routine", "routine"])):  # fmt: skip
        pd.DataFrame({**base, "direction": d}).to_parquet(tmp_path / f"{name}.parquet")
    monkeypatch.setattr(direction, "labels_path", lambda n: tmp_path / f"{n}.parquet")
    ag = replay.label_agreement("x", "y", 7)
    assert ag["items"] == 2 and ag["same"] == 1
    assert {"from": "distress", "to": "unclear", "items": 1} in ag["pairs"]


@pytest.mark.parametrize("ex", [
    "Zorbank N.A. and the Quill Rig, (555) 123-4567, www.zorbank.example, $1.5 billion",
    "On March 3, 2031 Issuer and Velta LLC amended the Credit Agreement; McXyz signed.",
    "",
])  # fmt: skip
def test_strong_property_no_rare_word_left_and_levels_nest(ex):
    from p4_knowledge_layer import strongmask as S

    gen = {"The", "Credit", "Agreement", "On", "March", "N.A"}
    outs = [S.strong(ex, gen, k) for k in S.LEVELS]
    assert all(S.residual(x, gen) == 0 for x in outs)
    assert outs == [S.strong(ex, gen, k) for k in S.LEVELS]  # deterministic
    # Levels nest: each is the level below plus its own substitution, nothing else changes.
    assert outs[1] == S._AMOUNT.sub("[amount]", outs[0])
    assert outs[2] == S._DATE.sub("[month]", outs[1])


def test_strongmask_probe_no_level_passes_abandons_trial(monkeypatch, tmp_path):
    from p2_research_validation.ledger import Ledger
    from p4_knowledge_layer import run as R

    rows = pd.DataFrame({"cik": [7, 7], "accn": ["a", "b"]})
    monkeypatch.setattr(R, "load_env", lambda: None)
    monkeypatch.setattr(R, "sec_fetcher", lambda: None)
    monkeypatch.setattr(R, "strong_setup", lambda f: (rows, rows, {}, {"The"}, "h"))
    monkeypatch.setattr(R.replay, "event_and_issuers", lambda: ({"cik": 7}, [7]))
    monkeypatch.setattr(R, "masked_excerpts", lambda *a: (["Zorbank one", "Zorbank two"],
                                                          {7: None}))  # fmt: skip
    monkeypatch.setattr(R, "identify", lambda *a: {"ok": True, "named_issuer": True,
                                                   "confidence": "high",
                                                   "real_year_guessed": False})  # fmt: skip
    monkeypatch.setattr(R, "probe_path", lambda: tmp_path / "probe.json")
    monkeypatch.setattr(R, "Ledger", lambda: Ledger(tmp_path / "ledger"))
    monkeypatch.setattr("p2_research_validation.ledger.git_state", lambda: ("x", False))
    out = R.strongmask_probe()
    assert out["level"] is None and len(out["levels"]) == len(R.strongmask.LEVELS)
    assert Ledger(tmp_path / "ledger").trial(R.STRONG_TRIAL)["status"] == "abandon"
    with pytest.raises(RuntimeError):
        R.strong_direction()


def test_strong_keeps_possessive_and_hyphenated_placeholders():
    from p4_knowledge_layer import strongmask as S

    out = S.strong("Issuer's lenders and TICKR-listed notes; Zorbank's consent.", set(), 1)
    assert "Issuer's" in out and "TICKR-listed" in out and "Name1's" in out
