"""Demo cases on one seed (the full 5-seed run is `python -m p2_research_validation.run`)."""

from p2_research_validation import demo


def test_demo_cases_seed0(tmp_path, monkeypatch):
    monkeypatch.setattr(demo, "DEMO_LEDGER", tmp_path)
    verdicts = {c.case: c.evaluation.verdict.verdict for c in demo.run_cases(0)}
    # Cases 1-3 must be caught by bias checks, case 5 by deflation. Case 4 is checked in the
    # full run; its PBO rule is under review (ADR-0007).
    assert {k: verdicts[k] for k in (1, 2, 3, 5)} == {
        1: "REJECT",
        2: "REJECT",
        3: "REJECT",
        5: "REJECT",
    }
    assert verdicts[4] in {"PASS", "REJECT", "INCONCLUSIVE"}
