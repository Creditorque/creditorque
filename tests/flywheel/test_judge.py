"""The flywheel's own judge (ADR-0034): ledger rules, splits, the two tests against known
values and their defining properties, and the family verdict."""

import ast
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats as sps

from flywheel import judge as J


def _pred(d, dates, entities):
    """Rows whose loss difference is exactly ``d``: label 0, and ref = sqrt(d) or, for a
    negative d, score = sqrt(-d)."""
    d = np.asarray(d, float)
    return pd.DataFrame({
        "decision_at": pd.to_datetime("2020-03-31") + pd.to_timedelta(np.asarray(dates) * 91, "D"),
        "entity_id": entities, "label": 0.0,
        "ref": np.sqrt(np.clip(d, 0, None)), "score": np.sqrt(np.clip(-d, 0, None)),
    })  # fmt: skip


def test_the_flywheel_imports_no_other_package_of_this_repository():
    root = Path(J.__file__).parent
    banned = ("common", "p1_", "p2_", "p3_", "p4_", "p5_", "site_export", "scripts")
    for f in root.glob("*.py"):
        for node in ast.walk(ast.parse(f.read_text())):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else (
                [node.module or ""] if isinstance(node, ast.ImportFrom) and node.level == 0 else []
            )  # fmt: skip
            assert not [n for n in names if n.startswith(banned)], f.name


# --- Ledger ----------------------------------------------------------------------------


def test_ledger_registers_once_ends_once_and_closes_families(tmp_path):
    led = J.Ledger(tmp_path)
    assert led.events() == [] and not led.family_closed("f")
    led.register("f", "a", "h", {"x": 1})
    led.register("f", "b", "h", {})
    assert led.status("a") == "registered"
    with pytest.raises(ValueError, match="already registered"):
        led.register("f", "a", "h", {})
    with pytest.raises(KeyError):
        led.status("nobody")
    led.complete("a", {"p_value": 0.5})
    with pytest.raises(ValueError, match="already ended"):
        led.fail("a", "twice")
    led.fail("b", "crashed")
    assert (led.status("a"), led.status("b")) == ("complete", "fail")
    led.close("f")
    with pytest.raises(ValueError, match="closed"):
        led.register("f", "c", "h", {})
    with pytest.raises(ValueError, match="already closed"):
        led.close("f")
    # A failed trial stays in the family with no metrics: it still counts in the family size.
    assert led.family("f") == {"a": {"p_value": 0.5}, "b": None} and led.family("g") == {}
    assert J.Ledger(tmp_path).events() == led.events()  # it is the file, not the object


def test_config_hash_ignores_key_order():
    assert J.config_hash({"a": 1, "b": 2}) == J.config_hash({"b": 2, "a": 1})
    assert J.config_hash({"a": 1}) != J.config_hash({"a": 2})


# --- Splits ----------------------------------------------------------------------------


def test_walk_forward_blocks_and_purge_on_a_hand_built_panel():
    # 7 quarterly dates, labels resolve 2 quarters later, 2 issuers per date.
    dates = pd.date_range("2020-03-31", periods=7, freq="QE")
    rows = pd.DataFrame({"decision_at": np.repeat(dates, 2)})
    rows["label_end"] = rows["decision_at"] + pd.offsets.QuarterEnd(2)
    (tr1, te1), (tr2, te2) = J.walk_forward(rows, min_train_dates=3, test_dates=2)
    # Block 1 tests dates 3-4. Dates 1 and 2 resolve at dates 3 and 4: still open, purged.
    assert sorted(set(rows["decision_at"].iloc[te1])) == list(dates[3:5])
    assert sorted(set(rows["decision_at"].iloc[tr1])) == [dates[0]]
    # Block 2 tests dates 5-6 and trains on dates 0-2 (date 3 resolves at date 5).
    assert sorted(set(rows["decision_at"].iloc[te2])) == list(dates[5:7])
    assert sorted(set(rows["decision_at"].iloc[tr2])) == list(dates[:3])


# --- Tests -----------------------------------------------------------------------------


def test_block_means_layout_and_signflip_known_values():
    # 7 dates, block 2 -> 3 blocks, the short last date joins block 3: means 1, 2, 6.
    pred = _pred([1, 1, 2, 2, 3, 6, 9], range(7), list("abcdefg"))
    means = J.block_means(pred, 2)
    assert means.tolist() == pytest.approx([1.0, 2.0, 6.0])
    assert J.signflip_pvalue(means) == 1 / 8  # only all-plus reaches the sum of 9
    # Means 1, 2, -6: the sums are +-9, +-7, +-5, +-3 and five of the eight are >= -3.
    assert J.signflip_pvalue(np.array([1.0, 2.0, -6.0])) == 5 / 8
    # Ties count; no skill at all gives 1.
    assert J.signflip_pvalue(np.array([1.0, -1.0])) == 0.75
    assert J.signflip_pvalue(np.zeros(2)) == 1.0 and J.signflip_pvalue(np.array([np.nan])) == 1.0


def test_signflip_cannot_go_below_one_over_two_to_the_blocks():
    for b in (1, 3, 6, 12):
        assert J.signflip_pvalue(np.full(b, 5.0)) == 1 / 2**b
    assert 1 / 2**5 > J.P_PASS >= 1 / 2**6  # so nothing passes with fewer than 6 blocks


def test_signflip_holds_its_level_without_normality():
    # Defining property: exact under symmetry, so with no skill p <= a happens at most a of the
    # time, here with 10 blocks of very unequal spread and heavy tails.
    rng = np.random.default_rng(13)
    scale = np.array([0.1, 0.1, 0.1, 1, 1, 1, 1, 5, 5, 20])
    ps = np.array([J.signflip_pvalue(scale * rng.standard_t(2, size=10)) for _ in range(4000)])
    for a in (0.05, 0.025, 0.0045):
        assert (ps <= a).mean() <= a + 3 * np.sqrt(a / 4000)
    assert (ps <= 0.05).mean() > 0.03  # and not far below it


def test_signflip_drawn_assignments_agree_with_the_exact_count(monkeypatch):
    means = np.random.default_rng(14).normal(0.4, 1, 14)
    exact = J.signflip_pvalue(means)
    monkeypatch.setattr(J, "EXACT_MAX_BLOCKS", 8)
    assert J.signflip_pvalue(means) == pytest.approx(exact, abs=4 * np.sqrt(exact / J.DRAWS))


def test_issuer_pvalue_known_values():
    # Issuer a: rows 1, 3; b: 2; c: 6. Mean 3; centred sums -2, -1, 3.
    pred = _pred([1, 3, 2, 6], [0, 1, 0, 0], ["a", "a", "b", "c"])
    se = np.sqrt(3 / 2 * (4 + 1 + 9)) / 4
    assert J.issuer_pvalue(pred) == pytest.approx(float(sps.t.sf(3 / se, 2)))
    assert J.issuer_pvalue(_pred([1, 2], [0, 1], ["a", "a"])) == 1.0  # one issuer
    assert J.issuer_pvalue(_pred([1, 1], [0, 0], ["a", "b"])) == 1.0  # no spread
    # Rows without an issuer id are one cluster, not dropped from the variance.
    assert J.issuer_pvalue(pred.assign(entity_id=["a", "a", None, "c"])) == J.issuer_pvalue(pred)
    # One row per issuer is the ordinary one-sample t-test.
    d = np.random.default_rng(3).normal(0.3, 1, 40)
    one_each = _pred(d, np.zeros(40), np.arange(40))
    assert J.issuer_pvalue(one_each) == pytest.approx(
        sps.ttest_1samp(d, 0, alternative="greater").pvalue
    )


def test_issuer_test_holds_its_level_when_issuers_persist():
    # 30 issuers x 20 dates, each issuer with its own persistent loss difference of mean 0.
    rng = np.random.default_rng(12)
    ent, dates = np.repeat(np.arange(30), 20), np.tile(np.arange(20), 30)
    ps, naive = [], []
    for _ in range(3000):
        d = rng.normal(size=30)[ent] + 0.5 * rng.normal(size=600)
        ps.append(J.issuer_pvalue(_pred(d, dates, ent)))
        naive.append(d.mean() / (d.std(ddof=1) / np.sqrt(600)) > 1.96)
    assert (np.array(ps) <= 0.025).mean() == pytest.approx(0.025, abs=0.01)
    assert np.mean(naive) > 0.2  # treating rows as independent rejects far too often


def test_benjamini_hochberg_textbook_example_and_bound():
    # Benjamini and Hochberg (1995), 15 p-values; at q = 0.05 the first four are rejected.
    p = [0.0001, 0.0004, 0.0019, 0.0095, 0.0201, 0.0278, 0.0298, 0.0344,
         0.0459, 0.3240, 0.4262, 0.5719, 0.6528, 0.7590, 1.0000]  # fmt: skip
    rejected, adjusted = J.benjamini_hochberg(p, q=0.05)
    assert rejected.sum() == 4 and rejected[:4].all() and (adjusted >= np.array(p)).all()
    u = np.random.default_rng(6).uniform(size=200)
    assert J.benjamini_hochberg(u)[0].sum() <= (u <= J.FDR_Q).sum()


def test_brier_skill_known_values():
    y = pd.DataFrame({"label": [0.0, 0, 1, 1], "score": [0.0, 0, 1, 1], "ref": 0.5})
    assert J.brier_skill(y) == 1.0
    assert J.brier_skill(y.assign(score=0.5)) == 0.0
    assert np.isnan(J.brier_skill(y.assign(ref=y["label"])))  # a perfect reference


# --- Verdict ---------------------------------------------------------------------------


def _family(tmp_path, ids):
    led = J.Ledger(tmp_path)
    for i in ids:
        led.register("f", i, "h", {})
    return led


def test_judge_family_needs_a_closed_family_and_only_its_own_trials(tmp_path):
    led = _family(tmp_path, ["a"])
    pred = _pred([1.0] * 8, range(8), range(8))
    with pytest.raises(ValueError, match="still open"):
        J.judge_family(led, "f", {"a": pred}, block=1)
    led.register("g", "other", "h", {})
    led.close("f")
    with pytest.raises(ValueError, match="not registered in family f"):
        J.judge_family(led, "f", {"a": pred, "other": pred}, block=1)
    # The refused call completed nothing: both trials can still be judged.
    assert (led.status("a"), led.status("other")) == ("registered", "registered")


def test_verdicts_pass_inconclusive_reject_and_unfinished_trials_count_as_one(tmp_path):
    steady = _pred(np.tile([1.0, 1.2], 16), np.repeat(np.arange(8), 4), np.tile(np.arange(4), 8))
    weak = steady.assign(score=steady["ref"] * 1.5)  # worse than the reference everywhere
    # Alone in its family, 8 steady blocks pass: p = 1/256.
    led = _family(tmp_path / "one", ["a"])
    led.close("f")
    (j,) = J.judge_family(led, "f", {"a": steady}, block=1).values()
    assert (j.verdict, j.p_value, j.n_trials, j.n_blocks) == (J.PASS, 1 / 256, 1, 8)
    assert led.status("a") == "complete" and j.bss > 0
    # In a family of 30 where the other 29 never completed, the same evidence is not enough:
    # 30 x 1/256 = 0.117 > 0.10. Below the single-test level but not past the family.
    led = _family(tmp_path / "thirty", ["a", "bad", *[f"t{k}" for k in range(28)]])
    led.fail("t0", "crashed")
    led.close("f")
    out = J.judge_family(led, "f", {"a": steady, "bad": weak}, block=1)
    assert out["a"].verdict == J.INCONCLUSIVE and out["a"].n_trials == 30
    assert out["a"].p_value_bh == pytest.approx(30 / 256)
    assert out["bad"].verdict == J.REJECT and out["bad"].p_value > J.P_PASS and out["bad"].bss < 0


def test_three_blocks_never_pass_however_strong(tmp_path):
    led = _family(tmp_path, ["a"])
    led.close("f")
    strong = _pred(np.full(12, 9.0) + np.arange(12) % 2, np.repeat(np.arange(3), 4), np.arange(12))
    (j,) = J.judge_family(led, "f", {"a": strong}, block=1).values()
    assert j.verdict == J.REJECT and j.p_value == 1 / 8
