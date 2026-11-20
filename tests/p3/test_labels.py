import pandas as pd
import pytest

from p3_predictive_signals import labels as L

NOTICE = "The Company issued a notice of redemption for all of its 5.25% Senior Notes due 2030."


def test_rule_notice_near_notes_is_event():
    assert L.rule(NOTICE, "8.01,9.01")


@pytest.mark.parametrize("items", ["1.01,2.03,9.01", "2.03", "1.01"])
def test_rule_new_issue_goes_to_llm(items):
    assert not L.rule(NOTICE, items)


def test_rule_preferred_or_no_debt_word_is_not_rule_event():
    assert not L.rule("A notice of redemption for the Series A preferred stock.", "8.01")
    assert not L.rule("Notice of redemption of the warrants was given.", "8.01")


def test_rule_window_is_bounded():
    far = "notice of redemption" + " x" * 400 + " notes"
    assert not L.rule(far, "8.01")
    assert L.rule("called for redemption" + " x" * 100 + " debentures", "8.01")


def test_quote_found_whitespace_and_case_insensitive_and_bounded():
    assert L.quote_found("NOTICE of  redemption for all", NOTICE)
    assert not L.quote_found("notice of call", NOTICE)
    assert not L.quote_found("", NOTICE)
    assert not L.quote_found(" ".join(["word"] * 41), " ".join(["word"] * 50))


def test_llm_text_keeps_phrase_windows_within_limit():
    text = "a" * 5000 + " will redeem the notes " + "b" * 5000
    out = L.llm_text(text, limit=3000)
    assert "will redeem" in out and len(out) <= 3000
    assert L.llm_text("no phrase here", limit=5) == "no ph"


def _hit(accn, doc, ft, phrase, ciks=(1, 2), form="8-K", items="8.01"):
    return {"accn": accn, "doc": doc, "form": form, "file_type": ft, "filed": "2015-01-05",
            "ciks": list(ciks), "items": items, "phrase": phrase}  # fmt: skip


def test_candidates_original_8k_notice_docs_universe_ciks_and_coregistrants():
    hits = pd.DataFrame(
        [
            _hit("a1", "d1.htm", "8-K", "redeem all"),
            _hit("a1", "ex99.htm", "EX-99.1", "will redeem"),
            _hit("a1", "ex4.htm", "EX-4.1", "notice of redemption"),  # contract: ignored
            _hit("a2", "d2.htm", "8-K/A", "redeem all", ciks=(1,), form="8-K/A"),
            _hit("a3", "d3.htm", "8-K", "redeem all", ciks=(9,)),
            _hit("a4", "ex10.htm", "EX-10.1", "tender offer"),  # only a contract matched
        ]
    )
    c = L.candidates(hits, {1, 2})
    assert c[["cik", "accn"]].values.tolist() == [[1, "a1"], [2, "a1"]]
    assert c.loc[0, "docs"] == ["ex99.htm"]  # tie on phrases: EX-99 before the body
    assert c.loc[0, "phrases"] == ["redeem all", "will redeem"]


def test_pick_doc_prefers_strong_phrase_then_phrase_count():
    h = pd.DataFrame(
        [
            _hit("a", "ex99.htm", "EX-99.1", "tender offer"),
            _hit("a", "ex99.htm", "EX-99.1", "will redeem"),
            _hit("a", "body.htm", "8-K", "called for redemption"),
            _hit("b", "ex99.htm", "EX-99.1", "redeem all"),
            _hit("b", "body.htm", "8-K", "redeem all"),
            _hit("b", "body.htm", "8-K", "will redeem"),
        ]
    )
    assert L.pick_doc(h).to_dict() == {"a": "body.htm", "b": "body.htm"}


def test_prefilter_needs_phrase_near_debt_word():
    assert L.prefilter("The Company commenced a tender offer for its 6% Senior Notes due 2028.")
    assert not L.prefilter("The Company commenced a tender offer for all outstanding shares.")
    assert not L.prefilter("tender offer" + " x" * 400 + " bonds")
    assert not L.prefilter("Senior Notes due 2028 were issued at par.")


def test_decision_times_45_days_21h_after_quarter_end():
    d = L.decision_times("2011-01-01", pd.Timestamp("2011-12-31", tz="UTC"))
    assert d[0] == pd.Timestamp("2011-05-15 21:00", tz="UTC")
    assert len(d) == 3  # Q4 2011's decision falls in 2012


def _universe():
    m = pd.to_datetime(["2011-04-29", "2011-05-31"]).tz_localize("UTC")
    return pd.DataFrame({"cik": [1, 2, 1], "decision_at": [m[0], m[0], m[1]]})


def test_build_labels_strictly_after_and_window_end_inclusive():
    d0 = pd.Timestamp("2011-05-15 21:00", tz="UTC")
    events = pd.DataFrame({"cik": [1, 2], "available_at": [d0, d0 + L.HORIZON]})
    p = L.build_labels(_universe(), events, "2011-01-01", pd.Timestamp("2012-01-01", tz="UTC"))
    first = p[p["decision_at"] == d0].set_index("cik")
    assert first.loc[1, "label"] == 0  # event at decision_at is not after it
    assert first.loc[2, "label"] == 1  # event at the window end counts
    assert (first["universe_month"] == pd.Timestamp("2011-04-29", tz="UTC")).all()
    assert p["decision_at"].max() + L.HORIZON <= pd.Timestamp("2012-01-01", tz="UTC")


def test_build_labels_property_label_iff_event_in_window():
    rng = pd.Series(range(40))
    base = pd.Timestamp("2011-01-01", tz="UTC")
    events = pd.DataFrame({"cik": 1, "available_at": base + pd.to_timedelta(rng * 23, "D")})
    uni = pd.DataFrame({"cik": 1, "decision_at": pd.date_range("2011-01-31", periods=36,
                                                               freq="ME", tz="UTC")})  # fmt: skip
    p = L.build_labels(uni, events, "2011-01-01", pd.Timestamp("2014-01-01", tz="UTC"))
    for _, r in p.iterrows():
        e = events["available_at"]
        n = ((e > r["decision_at"]) & (e <= r["decision_at"] + L.HORIZON)).sum()
        assert r["events"] == n and r["label"] == int(n > 0)


class FakeFetcher:
    """Serves search pages from ``totals`` (query start, end -> total hits); records keys."""

    def __init__(self, totals, tmp_path):
        self.totals, self.tmp, self.keys = totals, tmp_path, []

    def get(self, url, key):
        import json
        from urllib.parse import parse_qs, urlparse

        self.keys.append(key)
        q = parse_qs(urlparse(url).query)
        total = self.totals[(q["startdt"][0], q["enddt"][0])]
        off = int(q["from"][0])
        n = max(0, min(L.PAGE, total - off))
        hits = [{"_id": f"0000-{off + i}:d{off + i}.htm", "_source": {
            "adsh": f"0000-{off + i}", "form": "8-K", "file_type": "8-K",
            "file_date": q["startdt"][0], "ciks": ["0000000001"], "items": ["8.01"]}}
            for i in range(n)]  # fmt: skip
        p = self.tmp / key.replace("/", "_")
        p.write_text(json.dumps({"hits": {"total": {"value": total}, "hits": hits}}))
        return p


def test_search_pages_until_total(tmp_path):
    f = FakeFetcher({("2015-01-01", "2015-03-31"): 250}, tmp_path)
    hits = L.search(f, "redeem all", "2015-01-01", "2015-03-31")
    assert len(hits) == 250 and len({h["accn"] for h in hits}) == 250
    assert len(f.keys) == 3 and len(set(f.keys)) == 3


def test_search_quarter_splits_capped_quarter_into_months(tmp_path):
    totals = {("2015-01-01", "2015-03-31"): L.FTS_CAP, ("2015-01-01", "2015-01-31"): 5,
              ("2015-02-01", "2015-02-28"): 0, ("2015-03-01", "2015-03-31"): 7}  # fmt: skip
    f = FakeFetcher(totals, tmp_path)
    hits = L.search_quarter(f, "tender offer", "2015-01-01", "2015-03-31")
    assert len(hits) == 12
    assert len(set(f.keys)) == len(f.keys)  # a month never reuses the quarter's cached page


def test_classify_rejects_duplicate_filings():
    rows = pd.DataFrame({"accn": ["a", "a"], "cik": [1, 2]})
    with pytest.raises(ValueError):
        L.classify(rows, ["t", "t"])


def test_events_available_at_end_of_eastern_day_in_utc():
    s = L.events_available_at(pd.Series(["2015-01-05", "2015-07-06"]))
    assert s[0] == pd.Timestamp("2015-01-06 04:59:59", tz="UTC")  # EST, UTC-5
    assert s[1] == pd.Timestamp("2015-07-07 03:59:59", tz="UTC")  # EDT, UTC-4


def test_route_groups_rule_first_then_prefilter_then_kind():
    from p3_predictive_signals.run import group

    c = pd.DataFrame({
        "rule": [True, False, False, False, False],
        "to_llm": [True, False, True, True, True],
        "items": ["2.03", "8.01", "1.01,9.01", "8.01", "8.01"],
        "phrases": [["tender offer"], ["redeem all"], ["tender offer"], ["tender offer"],
                    ["redeem all", "tender offer"]],
    })  # fmt: skip
    assert group(c).tolist() == [
        "rule", "filtered", "llm:new-issue", "llm:tender-only", "llm:other"
    ]  # fmt: skip


def test_reference_draw_is_proportional_exact_and_reproducible():
    from p3_predictive_signals import reference as R

    g = ["llm:new-issue"] * 590 + ["llm:tender-only"] * 270 + ["llm:other"] * 140 + ["rule"] * 50
    c = pd.DataFrame({"accn": [f"a{i}" for i in range(len(g))], "group": g})
    s = R.draw(c, size=150)
    assert len(s) == 150 and s["accn"].is_unique and "rule" not in set(s["group"])
    assert s["group"].value_counts().to_dict() == {"llm:new-issue": 89, "llm:tender-only": 40,
                                                   "llm:other": 21}  # fmt: skip
    assert s["accn"].tolist() == R.draw(c, size=150)["accn"].tolist()


def test_reference_agree_and_score():
    from p3_predictive_signals import reference as R

    a = pd.Series(["event", "event", "not_event", "unclear", "event", "not_event"])
    b = pd.Series(["event", "not_event", "not_event", "unclear", "event", "not_event"])
    ref = R.agree(a, b)
    assert ref.tolist() == ["event", "unclear", "not_event", "unclear", "event", "not_event"]
    out = R.score(ref, pd.Series([True, True, True, True, False, False]))
    assert (out["scored"], out["events"], out["tp"], out["fp"], out["fn"]) == (4, 2, 1, 1, 1)
    assert out["precision"] == 0.5 and out["recall"] == 0.5
    assert out["precision_ci"][0] < 0.5 < out["precision_ci"][1]


def test_reference_choose_takes_cheapest_that_clears_both_bars():
    from p3_predictive_signals import reference as R

    sc = {"jev": {"precision": 0.95, "recall": 0.8}, "haiku": {"precision": 0.9, "recall": 0.85},
          "sonnet": {"precision": 0.97, "recall": 0.95}}  # fmt: skip
    assert R.choose(sc) == "haiku"
    assert R.choose({"jev": {"precision": None, "recall": None}}) == "claude-p-sonnet"


def test_llm_spans_are_the_offsets_of_llm_text():
    text = (
        "x" * 5000
        + " notice of redemption of the notes "
        + "y" * 5000
        + " will redeem "
        + "z" * 900
    )
    spans = L.llm_spans(text, limit=3000)
    assert "\n...\n".join(text[a:b] for a, b in spans) == L.llm_text(text, limit=3000)
    assert sum(b - a for a, b in spans) <= 3000 and spans[0][0] == 4001
    assert L.llm_spans("short", limit=10) == [(0, 5)]


def test_quote_reason_separates_failure_kinds():
    from p3_predictive_signals import reference as R

    text = "The Company’s 8% notes due 2018 will be redeemed on June 1."
    assert R.quote_reason("8% notes due 2018 will be redeemed", text) == "ok"
    assert R.quote_reason("The Company's 8% notes", text) == "typographic"
    assert R.quote_reason("notes will be called", text) == "not_verbatim"
    assert R.quote_reason("", text) == "empty"
    assert R.quote_reason("word " * 41, text) == "over_limit"


def test_events_table_rule_or_jev_yes_applies_to_every_coregistrant():
    from p3_predictive_signals.run import events_table

    c = pd.DataFrame({
        "cik": [1, 2, 3, 4, 5, 6], "accn": ["a", "b", "b", "c", "d", "e"],
        "filed": ["2020-01-02"] * 6, "fetched": [True, True, True, True, True, False],
        "rule": [True, False, False, False, False, True],
        "to_llm": [False, True, True, True, False, False],
    })  # fmt: skip
    jev = pd.DataFrame({"accn": ["b", "c"], "is_event": [True, False]})
    ev = events_table(c, jev)
    assert sorted(zip(ev["cik"], ev["source"], strict=True)) == [
        (1, "rule"),
        (2, "jev"),
        (3, "jev"),
    ]
    assert (ev["available_at"] > pd.Timestamp("2020-01-02", tz="UTC")).all()


def test_recall_stratum_needs_801_or_701_and_prospectus_within_92_days():
    from p3_predictive_signals.reference import recall_stratum

    d = pd.Timestamp
    idx = pd.DataFrame({
        "cik": [1, 1, 1, 2, 2, 3],
        "accn": ["a", "b", "p1", "c", "p2", "e"],
        "form": ["8-K", "8-K", "424B2", "8-K", "424B5", "8-K"],
        "items": ["8.01", "2.02", None, "7.01,9.01", None, "8.01"],
        "filed": [d("2020-01-01"), d("2020-01-01"), d("2020-03-01"), d("2020-01-01"),
                  d("2020-05-01"), d("2020-01-01")],
    })  # fmt: skip
    s = recall_stratum(idx, {"a"})
    assert list(s["accn"]) == ["a"] and bool(s["candidate"].iloc[0])  # c: 121 days; e: none


def test_audit_score_counts_disagreement_as_error_and_bounds_recall():
    from p3_predictive_signals.reference import audit_score

    ref = ["event"] * 14 + ["unclear"] + ["event"] * 15
    ref += ["not_event"] * 28 + ["event", "unclear"] + ["event"] * 3 + ["not_event"] * 57
    st = ["rule"] * 15 + ["jev_pos"] * 15 + ["jev_neg"] * 30 + ["filtered"] * 30 + ["recall"] * 30
    out = audit_score(pd.DataFrame({"stratum": st, "ref": ref}), 1000, 100)
    assert out["L1_rule_precision"]["k"] == 14 and not out["L1_rule_precision"]["held"]
    assert (
        out["L2_gate_precision"]["share"] == round(29 / 30, 3) and out["L2_gate_precision"]["held"]
    )
    assert out["jev_neg_missed"]["k"] == 1 and out["jev_neg_missed"]["disagreed"] == 1
    assert out["L4_filtered_events"]["k"] == 3 and not out["L4_filtered_events"]["held"]
    r = out["recall_stratum"]
    assert r["missed_estimate"] == 0 and r["recall"] == 1.0
    assert r["recall_ci"][0] < 1.0 == r["recall_ci"][1]
