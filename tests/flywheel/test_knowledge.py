"""The PM's notes, the knowledge layer, skills and insights (ADR-0038): digest, point in time,
evidence paths, the skill audit and the outcomes of insights and views."""

import json

import pandas as pd
import pytest

from flywheel import explore as E
from flywheel import know, pm
from flywheel.contracts import Insight, Skill, View
from flywheel.explore import Explore, skill_predictions
from flywheel.judge import PASS, Judgement, Ledger
from flywheel.kernel import HORIZON_Q, feature_at, label_end
from flywheel.learn import Learn
from flywheel.pit import AVAILABLE_AT
from flywheel.run import ALL as ALL_RINGS
from flywheel.run import late_records, run_seed, teams_complete
from flywheel.store import PITStore
from flywheel.world import EVENT, TRUTH, generate

W = generate(0, n_quarters=80)
Q = W.quarter_ends
NOTES = pm.notes(W)
ALL = pd.concat([W.records, NOTES], ignore_index=True)
PUBLIC_AT = dict(zip(ALL["source_id"], ALL[AVAILABLE_AT], strict=True))
EVENTS = W.records[W.records["field"] == EVENT].sort_values("period_end")


@pytest.fixture(scope="module")
def store():
    s = PITStore()
    s.append(ALL, at=ALL[AVAILABLE_AT].min())
    return s


def _members(theme):
    return sorted(i for i, th in W.exposure.items() if th == theme)


def _first_event(theme):
    e = EVENTS[EVENTS["issuer"] == theme].iloc[0]
    return e["source_id"], e["period_end"]


# --- the scripted PM -------------------------------------------------------------------


def test_the_pm_provides_three_skills_the_unpublished_links_and_three_views():
    notes = [json.loads(v) for v in NOTES["value"]]
    kinds = [n["kind"] for n in notes]
    assert kinds.count("skill") == 3 and kinds.count("view") == 3
    links = [n for n in notes if n["kind"] == "link"]
    assert sorted(n["issuer"] for n in links) == _members(TRUTH.pm_theme)
    assert {n["theme"] for n in links} == {TRUTH.pm_theme}
    assert NOTES["source_id"].is_unique and (NOTES["field"] == pm.NOTE).all()


def test_a_view_uses_only_figures_public_on_its_day():
    # The views are stated at quarter VIEW_Q. Changing every figure published after that day
    # must leave them as they are: the PM knows nothing the world has not made public.
    day = Q[pm.VIEW_Q]
    later = W.records[AVAILABLE_AT] > day
    blind = W.records.copy()
    fields = [TRUTH.factor, TRUTH.noise_fields[0]]  # the two fields the views are taken from
    blind.loc[later & blind["field"].isin(fields), "value"] = 99.0
    other = pm.notes(type(W)(W.seed, Q, blind, W.truth, W.exposure))
    views = lambda n: n[n["value"].str.contains('"view"')].reset_index(drop=True)  # noqa: E731
    pd.testing.assert_frame_equal(views(NOTES), views(other))
    assert (views(NOTES)[AVAILABLE_AT] == day).all() and len(views(NOTES)) == 3
    assert views(NOTES)["issuer"].is_unique  # one view per name


def test_a_world_too_short_for_the_view_day_has_no_views():
    short = pm.notes(generate(0))  # 40 quarters
    assert not short["value"].str.contains('"view"').any()
    assert len(short) == 3 + TRUTH.theme_size + 1  # skills, the PM's links, one question


# --- digest and the knowledge layer ----------------------------------------------------


def test_digest_turns_each_note_into_a_typed_record_that_keeps_its_source(store):
    skills, links, views = know.digest(store.as_of(Q[pm.VIEW_Q]))
    assert [s.skill_id for s in skills] == [
        "skill-shock",
        "skill-shock-decoy",
        "skill-shock-leverage",
    ]
    assert skills[0] == Skill(
        "skill-shock", TRUTH.real_themes, 4, None, "underweight", "note:skill-shock"
    )
    assert skills[1].themes == ("trade",) and skills[2].condition == (TRUTH.factor, "change")
    assert (
        len(links) == TRUTH.theme_size and links["source_id"].str.startswith("note:link-pm-").all()
    )
    assert len(views) == 3 and all(isinstance(v, View) and v.as_of == Q[pm.VIEW_Q] for v in views)
    # Before the view day the views are not known; the skills and links are.
    early = know.digest(store.as_of(Q[pm.VIEW_Q - 1]))
    assert len(early[0]) == 3 and len(early[1]) == TRUTH.theme_size and early[2] == []


def test_a_note_of_an_unknown_kind_is_refused():
    bad = NOTES.iloc[[0]].assign(
        value=json.dumps({"kind": "rumour", "id": "x"}), source_id="note:x"
    )
    with pytest.raises(ValueError, match="unknown kind"):
        know.digest(bad)


def test_the_layer_holds_published_and_pm_links_and_only_events_public_by_t(store):
    t = Q[20]
    lay = know.layer(store.as_of(t))
    assert len(lay.links) == 3 * TRUTH.theme_size  # two published themes and the PM's
    for theme in TRUTH.themes:
        assert sorted(lay.links[lay.links["theme"] == theme]["issuer"]) == _members(theme)
    assert (lay.events["day"] <= t).all() and len(lay.events) == (EVENTS["period_end"] <= t).sum()
    assert len(lay.events) < len(EVENTS)  # the later ones are not there yet


def test_reach_follows_an_event_to_its_theme_and_names_the_path(store):
    event_id, day = _first_event("energy")
    t = day + pd.offsets.QuarterEnd(0)
    lay = know.layer(store.as_of(t))
    got = know.reach(lay, event_id, t)
    assert sorted(i for i, _ in got) == _members("energy")
    for issuer, path in got:
        assert path == (event_id, f"link:{issuer}:energy")
    # An event the PM's links carry: the path's second record is the PM's note.
    rates_id, rates_day = _first_event(TRUTH.pm_theme)
    t2 = rates_day + pd.offsets.QuarterEnd(0)
    lay2 = know.layer(store.as_of(t2))
    assert {p[1] for _, p in know.reach(lay2, rates_id, t2)} == {
        f"note:link-pm-{i}" for i in _members(TRUTH.pm_theme)
    }
    # Asked the day before the event, with the full layer in hand, it still reaches nobody.
    full = know.layer(store.as_of(Q[-1]))
    assert know.reach(full, event_id, day - pd.Timedelta(days=1)) == []


# --- insights ----------------------------------------------------------------------------


def test_a_skill_fires_on_the_four_quarter_ends_after_an_event(store):
    # On real records; the window's two edges are pinned on a hand-built layer below.
    sk = Skill("energy-only", ("energy",), 4, None, "underweight", "note:test")
    event_id, day = _first_event("energy")
    k = Q.get_loc(day + pd.offsets.QuarterEnd(0))
    for j in range(k, k + 4):
        ins = know.insights(store, Q[j], [sk])
        assert sorted(i.issuer for i in ins) == _members("energy")
        assert all(i.as_of == Q[j] and i.skill_id == "energy-only" for i in ins)
        assert all(i.path[0].startswith("event:energy:") and len(i.path) == 2 for i in ins)


def test_every_record_on_every_path_was_public_on_the_insights_day(store):
    skills, _, _ = know.digest(store.as_of(Q[-1]))
    n = 0
    for t in Q[10:60:3]:
        fired = know.insights(store, t, skills)
        n += len(fired)
        assert late_records(fired, PUBLIC_AT) == 0
        for i in fired:
            assert i.path[0].startswith("event:") and len(i.path) >= 2
    assert n > 0


def test_the_look_ahead_check_counts_a_path_that_reads_ahead():
    event_id, day = _first_event("energy")
    issuer = _members("energy")[0]
    early = Insight(
        issuer, day - pd.Timedelta(days=1), "s", "underweight", (event_id, f"link:{issuer}:energy")
    )
    on_time = Insight(issuer, day, "s", "underweight", (event_id, f"link:{issuer}:energy"))
    assert (
        late_records([on_time], PUBLIC_AT) == 0 and late_records([early, on_time], PUBLIC_AT) == 1
    )


def test_the_condition_narrows_a_skill_to_issuers_whose_leverage_rose_and_cites_the_facts(store):
    skills, _, _ = know.digest(store.as_of(Q[-1]))
    plain, cond = skills[0], skills[2]
    seen = {"kept": 0, "dropped": 0}
    for t in Q[10:40]:
        wide = {i.issuer: i for i in know.insights(store, t, [plain])}
        narrow = {i.issuer: i for i in know.insights(store, t, [cond])}
        assert set(narrow) <= set(wide)
        rose = feature_at(store.as_of(t), TRUTH.factor, "change", pd.DatetimeIndex([t]))
        rose = set(rose[rose["x"] > 0]["issuer"])
        assert set(narrow) == set(wide) & rose  # exactly those whose leverage rose
        view = store.as_of(t)
        for issuer, ins in narrow.items():
            assert ins.path[:2] == wide[issuer].path and len(ins.path) == 4  # + two facts
            lev = view[view["source_id"].isin(ins.path[2:])].sort_values("period_end")["value"]
            assert float(lev.iloc[-1]) > float(lev.iloc[0])
        seen["kept"] += len(narrow)
        seen["dropped"] += len(wide) - len(narrow)
    assert seen["kept"] > 0 and seen["dropped"] > 0  # the condition both keeps and drops


# --- the skill's history and the audit ---------------------------------------------------


def test_skill_rows_cover_linked_issuers_on_resolved_dates_and_mark_the_firings(store):
    sk = know.digest(store.as_of(Q[-1]))[0][0]
    t = Q[60]
    rows = know.skill_rows(store, sk, t, Q)
    linked = set(_members("energy")) | set(_members("rates"))
    assert set(rows["issuer"]) == linked and (rows["decision_at"].map(label_end) <= t).all()
    assert rows.groupby("decision_at").size().eq(len(linked)).all()
    assert (rows["feature_available_at"] <= rows["decision_at"]).all()
    # x is 1 exactly where an insight would have fired that day.
    d = rows["decision_at"].iloc[len(rows) // 2]
    fired = {i.issuer for i in know.insights(store, d, [sk])}
    assert set(rows[(rows["decision_at"] == d) & (rows["x"] > 0)]["issuer"]) == fired
    on, off = know.measured_rates(rows)
    assert on == pytest.approx(rows[rows["x"] > 0]["label"].mean())
    assert off == pytest.approx(rows[rows["x"] == 0]["label"].mean()) and on > off


def test_measured_rates_fall_back_to_the_rate_of_all_rows_when_a_side_is_empty():
    r = pd.DataFrame({"x": [1.0, 1.0], "label": [1, 0]})
    assert know.measured_rates(r) == (0.5, 0.5)
    assert know.measured_rates(r.assign(x=0.0)) == (0.5, 0.5)


def test_a_skill_is_scored_only_where_it_fires(store):
    sk = know.digest(store.as_of(Q[-1]))[0][0]
    rows = know.skill_rows(store, sk, Q[60], Q)
    pred = skill_predictions(rows)
    x = rows.set_index(["decision_at", "issuer"])["x"]
    fired = x.reindex(pd.MultiIndex.from_frame(pred[["decision_at", "entity_id"]])).to_numpy() > 0
    assert (pred["score"][~fired] == pred["ref"][~fired]).all()  # no claim, no evidence
    assert (pred["score"][fired] != pred["ref"][fired]).any()
    assert pred["score"].between(0, 1).all() and pred["fold"].nunique() > 3
    late = rows.assign(feature_available_at=rows["decision_at"] + pd.Timedelta(days=1))
    with pytest.raises(ValueError, match="not yet available"):
        skill_predictions(late)


def test_the_audit_judges_each_skill_once_in_a_family_of_its_own(store, tmp_path):
    ex = Explore(Ledger(tmp_path), "fam", Q, 0, agent=list)
    skills = know.digest(store.as_of(Q[-1]))[0]
    # At Q[8] the labelled history is too short: nothing is registered.
    assert ex.audit(store, Q[8], skills) == [] and not ex.ledger.events()
    ok = ex.audit(store, Q[60], skills)
    n = len(ex.ledger.events())
    assert ex.ledger.family_closed("fam.skills") and set(ex.ledger.family("fam.skills")) == {
        s.skill_id for s in skills
    }
    assert {r["n_trials"] for r in ex.skill_report.values()} == {3}
    assert (
        ex.skill_report["skill-shock"]["rate_fired"]
        > ex.skill_report["skill-shock"]["rate_not_fired"]
    )
    assert ex.audit(store, Q[61], skills) == ok and len(ex.ledger.events()) == n  # judged once
    assert not ex.ledger.events() or "fam" not in {e.get("family") for e in ex.ledger.events()}


def test_a_skill_whose_firing_lowers_the_rate_is_not_approved_even_if_the_judge_passes_it(
    store, tmp_path, monkeypatch
):
    skills = know.digest(store.as_of(Q[-1]))[0]

    def passes(ledger, family, preds, *a):
        return {k: Judgement(PASS, 0.1, 0.001, 0.003, 3, 12) for k in preds}

    monkeypatch.setattr(E, "judge_family", passes)
    up = Explore(Ledger(tmp_path / "up"), "fam", Q, 0, agent=list)
    monkeypatch.setattr(know, "measured_rates", lambda rows: (0.30, 0.05))
    assert up.audit(store, Q[60], skills) == [s.skill_id for s in skills]
    down = Explore(Ledger(tmp_path / "down"), "fam", Q, 0, agent=list)
    monkeypatch.setattr(know, "measured_rates", lambda rows: (0.02, 0.05))
    assert down.audit(store, Q[60], skills) == [] and len(down.skill_report) == 3


def test_an_approved_skill_is_withdrawn_on_its_live_record_like_a_spec(store, tmp_path):
    from flywheel.contracts import SpecRecord

    ex = Explore(Ledger(tmp_path), "fam", Q, 0, agent=list)
    ex.skills_passed = ["a", "b"]
    bad = {"a": SpecRecord("a", (-1.0,) * E.SUSPEND_AFTER)}
    assert ex.audit(store, Q[60], [], bad) == ["b"] and ex.skills_withdrawn == ["a"]
    assert ex.audit(store, Q[61], [], {}) == ["a", "b"]


def test_an_approved_skills_insights_reach_systematic_credit_as_scores(store):
    sk = know.digest(store.as_of(Q[-1]))[0][0]
    t = next(t for t in Q[30:] if know.insights(store, t, [sk]))
    fired = know.insights(store, t, [sk])
    sc = know.insight_scores(store, t, sk, fired, Q)
    assert [s.issuer for s in sc] == [i.issuer for i in fired] and len({s.p for s in sc}) == 1
    assert all(s.fact_ids == i.path and s.as_of == t for s, i in zip(sc, fired, strict=True))
    assert all(s.spec_id == "skill-shock" and 0 < s.ref < s.p < 1 for s in sc)
    assert know.insight_scores(store, t, sk, [], Q) == []
    # The rate traded at t is measured on what was resolved by t: a store that never learns
    # anything after t gives the same number, and a later t (more resolved rows) another.
    cut = PITStore()
    known = ALL[ALL[AVAILABLE_AT] <= t]
    cut.append(known, at=known[AVAILABLE_AT].min())
    assert know.insight_scores(cut, t, sk, fired, Q)[0].p == sc[0].p
    later = Q[Q.get_loc(t) + 8]
    assert know.measured_rates(know.skill_rows(store, sk, later, Q))[0] != sc[0].p


# --- outcomes ------------------------------------------------------------------------------


def test_outcomes_grade_each_insight_and_view_a_year_later_and_not_before():
    s = PITStore()
    s.append(ALL, at=ALL[AVAILABLE_AT].min())
    t0 = Q[30]
    dg = W.records[(W.records["field"] == "downgrade") & (W.records[AVAILABLE_AT] > t0)]
    hit = dg[dg[AVAILABLE_AT] <= label_end(t0)]["issuer"].iloc[0]
    miss = next(
        i
        for i in sorted(W.exposure)
        if i not in set(dg[dg[AVAILABLE_AT] <= label_end(t0)]["issuer"])
    )
    ins = [Insight(hit, t0, "sk", "underweight", ()), Insight(miss, t0, "sk", "underweight", ())]
    views = [View("v1", hit, t0, "underweight", "r"), View("v2", miss, t0, "underweight", "r")]
    learn = Learn()
    learn.record([], [], ins, views)
    learn.record([], [], [], views)  # the same views again: each is graded once
    assert len(learn.pending_views) == 2
    learn.resolve(s, Q[30 + HORIZON_Q - 1])
    assert know.skill_records(s, Q[-1]) == {} and know.view_records(s, Q[-1]) == {}
    t1 = Q[30 + HORIZON_Q]
    learn.resolve(s, t1)
    assert know.skill_records(s, t1) == {"sk": {"insights": 2, "hits": 1}}
    assert know.view_records(s, t1) == {"v1": 1, "v2": 0}
    assert know.skill_records(s, t1 - pd.Timedelta(days=1)) == {}  # not known a day earlier
    assert learn.pending_insights == [] and learn.pending_views == []


# --- the loop --------------------------------------------------------------------------------


def test_one_seed_fires_insights_audits_the_skills_and_grades_the_views(tmp_path):
    out = run_seed(200, tmp_path, n_quarters=80, rings=ALL_RINGS)  # a development seed, 12 turns
    p = out["insight_paths"]
    assert p["insights"] > 0 and p["records"] >= 2 * p["insights"] and p["late"] == 0
    assert set(out["skills"]) == {"skill-shock", "skill-shock-decoy", "skill-shock-leverage"}
    assert {r["n_trials"] for r in out["skills"].values()} == {3}
    assert set(out["skills_passed"]) <= set(out["skills"])
    assert len(out["views"]) == 3 and set(out["views"].values()) <= {0, 1}
    # The four teams of ADR-0041 judged, and each report line is a trial that ended.
    assert teams_complete(out) and {k: t["registered"] for k, t in out["teams"].items()} == {
        "signal-search": 27, "skill-audit": 3, "event-impact-study": 2, "picked": 1
    }  # fmt: skip
    assert set(out["events"]) == {"event-energy", "event-trade"}
    assert set(out["answers"]) == {"question-rates"} and "question-rates" not in out["attribution"]
    # Only an approved rule can own a position.
    assert all(k in out["events_passed"] for k in out["attribution"] if k.startswith("event-"))
    assert sum(t["insights"] for t in out["turn_log"]) == p["insights"]
    # What the PM receives: one line per insight, with its path and whether it may trade.
    inbox = [
        json.loads(x) for x in (tmp_path / "seed_200" / "insights.jsonl").read_text().splitlines()
    ]
    assert len(inbox) == p["insights"] and sum(len(i["path"]) for i in inbox) == p["records"]
    assert {i["skill"] for i in inbox if i["approved"]} <= {
        *out["skills_passed"],
        *out["events_passed"],
    }
    assert all(i["action"] == "underweight" and i["path"][0].startswith("event:") for i in inbox)
    # Every insight old enough was graded, whether or not its skill was approved.
    graded = sum(r["insights"] for r in out["skill_records"].values())
    assert graded == sum(t["insights"] for t in out["turn_log"][:-HORIZON_Q])


def test_on_a_hand_built_layer_the_window_and_the_links_date_decide_who_is_reached():
    day = pd.Timestamp("2010-05-31")
    lay = know.Layer(
        links=pd.DataFrame(
            {
                "issuer": ["A", "B", "C"],
                "theme": ["energy", "energy", "trade"],
                "source_id": ["l:A", "l:B", "l:C"],
                # B's link is provided two quarters after the event.
                AVAILABLE_AT: pd.to_datetime(["2000-01-01", "2010-12-01", "2000-01-01"]),
            }
        ),
        events=pd.DataFrame({"theme": ["energy"], "day": [day], "source_id": ["e:1"]}),
    )
    sk = Skill("s", ("energy",), 4, None, "underweight", "note:s")
    ends = pd.date_range("2010-03-31", periods=7, freq="QE")
    fired = [sorted(know._fired(lay, sk, d, None)) for d in ends]
    # Not before the event; A for the four quarter ends after it; B only once its link is
    # known; nobody from the fifth quarter end on; C (another theme) never.
    assert fired == [[], ["A"], ["A"], ["A", "B"], ["A", "B"], [], []]
    assert know._fired(lay, sk, ends[3], None)["B"] == ("e:1", "l:B")
    assert know.reach(lay, "e:1", ends[2]) == [("A", ("e:1", "l:A"))]
    # The condition keeps only issuers it holds for, and adds their facts to the path.
    assert know._fired(lay, sk, ends[3], {"B": ["f1", "f2"]}) == {"B": ("e:1", "l:B", "f1", "f2")}


def _store_with(extra: dict) -> PITStore:
    """The full store plus one more PM note."""
    day = pd.Timestamp(extra.pop("day"))
    note = pd.DataFrame(
        {
            "issuer": [extra.get("issuer", "")],
            "field": pm.NOTE,
            "period_end": [day],
            "value": [json.dumps(extra)],
            AVAILABLE_AT: [day],
            "source_id": [f"note:{extra['id']}"],
        }
    )
    s = PITStore()
    both = pd.concat([ALL, note], ignore_index=True)
    s.append(both, at=both[AVAILABLE_AT].min())
    return s


def test_a_link_provided_later_puts_the_issuer_in_the_history_only_from_that_day():
    outsider = next(
        i for i in sorted(set(W.records["issuer"])) if i.startswith("I") and i not in W.exposure
    )
    s = _store_with(
        {"kind": "link", "id": "link-late", "issuer": outsider, "theme": "energy", "day": Q[20]}
    )
    sk = Skill("energy-only", ("energy",), 4, None, "underweight", "note:test")
    rows = know.skill_rows(s, sk, Q[60], Q)
    mine = rows[rows["issuer"] == outsider]
    assert mine["decision_at"].min() == Q[20] and len(mine) > 0
    assert (mine["feature_available_at"] <= mine["decision_at"]).all()
    assert rows[rows["decision_at"] < Q[20]]["issuer"].nunique() == TRUTH.theme_size


def test_an_issuer_linked_to_two_of_a_skills_themes_is_one_row_a_day():
    twice = _members("energy")[0]
    s = _store_with(
        {
            "kind": "link",
            "id": "link-two",
            "issuer": twice,
            "theme": "rates",
            "day": Q[0] - pd.Timedelta(days=5),
        }
    )
    sk = know.digest(s.as_of(Q[-1]))[0][0]  # the skill on energy or rates
    rows = know.skill_rows(s, sk, Q[60], Q)
    assert not rows.duplicated(["decision_at", "issuer"]).any()
    assert rows.groupby("decision_at").size().eq(2 * TRUTH.theme_size).all()


def test_with_two_events_in_the_window_the_path_names_the_later_one():
    lay = know.Layer(
        links=pd.DataFrame(
            {"issuer": ["A"], "theme": ["energy"], "source_id": ["l:A"],
             AVAILABLE_AT: pd.to_datetime(["2000-01-01"])}
        ),
        events=pd.DataFrame(
            {"theme": ["energy", "energy"], "source_id": ["e:new", "e:old"],
             "day": pd.to_datetime(["2010-08-31", "2010-02-28"])}
        ),
    )  # fmt: skip
    sk = Skill("s", ("energy",), 4, None, "underweight", "note:s")
    assert know._fired(lay, sk, pd.Timestamp("2010-09-30"), None) == {"A": ("e:new", "l:A")}
    assert know._fired(lay, sk, pd.Timestamp("2010-06-30"), None) == {"A": ("e:old", "l:A")}


def test_a_skill_that_turns_up_after_the_family_is_closed_is_refused(store, tmp_path):
    ex = Explore(Ledger(tmp_path), "fam", Q, 0, agent=list)
    skills = know.digest(store.as_of(Q[-1]))[0]
    ex.audit(store, Q[60], skills[:2])
    with pytest.raises(RuntimeError, match="closed"):
        ex.audit(store, Q[61], skills)
    assert set(ex.skill_report) == {s.skill_id for s in skills[:2]}
    assert all(isinstance(r["approved"], bool) for r in ex.skill_report.values())


def test_a_pm_in_a_world_with_no_decoy_theme_states_no_rule_about_nothing():
    w = generate(0, truth=type(TRUTH)(real_themes=TRUTH.themes))
    ids = [json.loads(v)["id"] for v in pm.notes(w)["value"] if '"skill"' in v]
    assert ids == ["skill-shock", "skill-shock-leverage"]


def test_a_skill_with_no_effect_is_rarely_passed_and_one_that_is_wrong_way_round_never():
    # Defining property of the skill test. 300 made-up histories: 20 issuers, 60 quarterly
    # dates, a skill that fires on 10 of them for four dates after each of its random events,
    # and downgrades that ignore it (5% a year). The judge may pass it in about 2.5%.
    import numpy as np

    from flywheel.judge import P_PASS, block_means, issuer_pvalue, signflip_pvalue

    dates = pd.date_range("2001-03-31", periods=60, freq="QE")

    def history(seed, effect):
        rng = np.random.default_rng(seed)
        shock = rng.random(len(dates)) < 0.15
        fired = np.convolve(shock, np.ones(4), "full")[: len(dates)] > 0
        hit = np.concatenate([np.zeros(4, bool), shock[:-4]])  # the 4th quarter after a shock
        rows = []
        for i in range(20):
            p = 0.0127 + effect * hit * (i < 10)
            dg = rng.random(len(dates)) < p
            for k in range(len(dates) - 4):
                rows.append(
                    (dates[k], f"I{i}", float(fired[k] and i < 10), int(dg[k + 1 : k + 5].any()))
                )
        r = pd.DataFrame(rows, columns=["decision_at", "issuer", "x", "label"])
        return r.assign(
            feature_available_at=r["decision_at"], label_end=r["decision_at"].map(label_end)
        )

    def p_value(rows):
        pred = skill_predictions(rows)
        return max(signflip_pvalue(block_means(pred, HORIZON_Q)), issuer_pvalue(pred))

    null = [p_value(history(1000 + s, 0.0)) for s in range(300)]
    assert np.mean(np.array(null) <= P_PASS) <= 0.05  # 2.5% nominal, with room for 300 draws
    # A skill whose firing lowers the rate (issuers are safer after its events) is not passed.
    wrong = [p_value(history(2000 + s, -0.0127)) for s in range(40)]
    assert not (np.array(wrong) <= P_PASS).any()  # without the direction rule one of these passes
    # One with the planted effect is found far more often: about half the time with a single
    # theme of 10 issuers (the acceptance skill names two themes for this reason, ADR-0038).
    real = [p_value(history(3000 + s, 0.3)) for s in range(40)]
    assert np.mean(np.array(real) <= P_PASS) >= 0.35
