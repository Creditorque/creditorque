"""p5 minimum run (ADR-0031): an LLM proposes 30 credit factors, code and p2 judge them.

Steps: one generator call (``claude -p``) -> register all hypotheses in one p2 family and close
it -> parse each in the expression language -> p1 Q5 - Q1 backtest on real bond excess returns
over the discovery period -> p2 verdict (two passes, as p1) -> a PASS is backtested once on the
36-month holdout in a second family -> one critic call that sees expressions and verdicts, not
rationales -> ``reports/p5/<run_id>/``: hypotheses.jsonl, funnel.json, writeback.jsonl, and a p2
report per judged trial.

Reproduce: ``uv run python -m p5_autonomous_research.run --n 30``. The generator and critic calls
are cached (``data/llm_cache/``), so a rerun reproduces the run on the same trial ids.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections.abc import Callable
from functools import partial
from pathlib import Path

import pandas as pd

from common import llm
from common.pit import assert_no_look_ahead
from p1_systematic_credit import backtest, data, panel
from p2_research_validation.evaluate import evaluate_strategy
from p2_research_validation.ledger import TERMINAL, Ledger
from p2_research_validation.report import write_report

from .catalog import FIELDS
from .gate import Periods, backtest_period, scores, sharpe_interval
from .language import ExpressionError, parse

MODULE = "p5_autonomous_research"
PROMPTS = Path(__file__).parent / "prompts"
SYSTEM = "You are a careful quantitative credit researcher. Answer only with the requested JSON."


def template(name: str) -> tuple[str, str]:
    """(version, body) of ``prompts/<name>.md``."""
    head, body = (PROMPTS / f"{name}.md").read_text().split("---\n", 1)
    return head.split(":", 1)[1].strip(), body


def generator_schema(n: int) -> dict:
    item = {
        "type": "object",
        "properties": {
            "name": {"type": "string"},
            "rationale": {"type": "string"},
            "expression": {"type": "string"},
            "expected_sign": {"type": "string", "enum": ["+", "-"]},
        },
        "required": ["name", "rationale", "expression", "expected_sign"],
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {
            "hypotheses": {"type": "array", "minItems": n, "maxItems": n, "items": item}
        },
        "required": ["hypotheses"],
        "additionalProperties": False,
    }


CRITIC_SCHEMA = {
    "type": "object",
    "properties": {
        "notes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"id": {"type": "string"}, "note": {"type": "string"}},
                "required": ["id", "note"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["notes"],
    "additionalProperties": False,
}


def generate(n: int, call: Callable[..., llm.Result] = llm.call) -> tuple[str, str, list[dict]]:
    """(run_id, call key, hypotheses). The run id hashes the hypotheses themselves, so the same
    answer is the same run, and a different answer (a lost cache) is a new run and family."""
    version, body = template("generator")
    fields = "\n".join(f"- {f}: {d}" for f, d in FIELDS.items())
    res = call("p5_generator", version, SYSTEM, body.format(fields=fields, n=n),
               generator_schema(n), input_ref=f"catalog, n={n}")  # fmt: skip
    if not res.ok:
        raise RuntimeError(f"generator call failed: {res.error}")
    hyps = res.output["hypotheses"]
    if len(hyps) != n:  # N is fixed before the run (ADR-0031); never trust the schema alone
        raise RuntimeError(f"generator returned {len(hyps)} hypotheses, not {n}")
    digest = hashlib.sha256(json.dumps(hyps, sort_keys=True).encode()).hexdigest()
    return f"p5_{digest[:10]}", res.key, hyps


def critique(rows: list[dict], call: Callable[..., llm.Result] = llm.call) -> dict[str, str]:
    """One note per hypothesis id; an empty dict if the call fails (notes never gate)."""
    version, body = template("critic")
    lines = "\n".join(
        f"{r['id']} | {r['expression']} | {r['stage']} | {r.get('verdict') or '-'} | "
        f"{'; '.join(r.get('reasons') or [r.get('stop_reason') or ''])} | "
        f"Sharpe {r.get('sharpe_sqrt12', float('nan')):.2f}"
        for r in rows
    )
    res = call("p5_critic", version, SYSTEM, body.format(rows=lines), CRITIC_SCHEMA,
               input_ref="discovery verdicts")  # fmt: skip
    return {x["id"]: x["note"] for x in res.output["notes"]} if res.ok else {}


def reference(grid: pd.DatetimeIndex) -> pd.DataFrame:
    """p1's bond-plan survivorship reference over the traded decisions of ``grid``."""
    ref = data.reference_universe(data.universe(), grid[:-1])
    linked = set(panel.store.read_table("issuer_cusip_map")["cik"])
    return ref[ref["entity_id"].isin(linked)]


def _params(h: dict) -> dict:
    return {k: h[k] for k in ("name", "expression", "expected_sign")} | {
        "one_way_bps": backtest.ONE_WAY_BPS
    }


def _register(ledger: Ledger, family: str, items: list[tuple[str, dict]], grid) -> None:
    known = {e["trial_id"]: e for e in ledger.events() if e["event"] == "register"}
    for tid, h in items:
        if tid in known:
            if known[tid]["params"] != _params(h):
                raise RuntimeError(f"{tid} is registered with other params; not the same run")
        else:
            ledger.register(
                family, MODULE, f"{h['name']}: {h['expression']} ({h['expected_sign']})",
                params=_params(h),
                data_range=(str(grid[0].date()), str(grid[-1].date())), trial_id=tid,
            )  # fmt: skip
    if not ledger.family_closed(family):
        ledger.close_family(family)


def judge(
    ledger: Ledger, items: list[tuple[str, dict]], feats, rets, grid, ref, out: Path
) -> dict[str, dict]:
    """Backtest and judge every trial in ``items`` (already registered, family closed)."""
    rows, results = {}, {}
    for tid, h in items:
        row = rows[tid] = {"id": tid, **h, "stage": "proposed"}
        try:
            tree = parse(h["expression"])
        except ExpressionError as e:
            row |= {"stage": "proposed", "stop_reason": f"not parsed: {e}"}
            if ledger.trial(tid)["status"] not in TERMINAL:
                ledger.fail(tid, f"not parsed: {e}")
            continue
        row["stage"] = "parsed"
        try:
            sign = 1 if h["expected_sign"] == "+" else -1
            results[tid] = backtest_period(scores(tree, sign, feats), feats, rets, grid)
        except Exception as e:  # noqa: BLE001  a crash is recorded, never retried
            row["stop_reason"] = f"crashed: {e!r}"[:300]
            if ledger.trial(tid)["status"] not in TERMINAL:
                ledger.fail(tid, row["stop_reason"])
    evs = {}
    for _pass in (1, 2):  # pass 1 completes every trial; pass 2 judges with the whole family
        for tid, r in results.items():
            try:
                evs[tid] = evaluate_strategy(r, tid, ledger, ref)
            except Exception as e:  # noqa: BLE001  recorded; the other trials still get judged
                rows[tid]["stop_reason"] = f"judge crashed: {e!r}"[:300]
                evs.pop(tid, None)
                if ledger.trial(tid)["status"] not in TERMINAL:
                    ledger.fail(tid, rows[tid]["stop_reason"])
        results = {t: r for t, r in results.items() if ledger.trial(t)["status"] == "complete"}
    for tid, ev in evs.items():
        write_report(ev, out)
        m = ev.metrics
        rows[tid].pop("stop_reason", None)  # a pass-1 crash that pass 2 judged is not a stop
        rows[tid] |= {
            "stage": "evaluated", "verdict": ev.verdict.verdict, "reasons": ev.verdict.reasons,
            **sharpe_interval(results[tid].returns), "dsr": m["dsr"],
            "dsr_project": m["dsr_project"], "pbo": m["pbo"], "n_trials": m["n_trials"],
        }  # fmt: skip
    return rows


def funnel(rows: list[dict], ledger: Ledger, family: str) -> dict:
    """Stage counts from the rows, and the same counts from the ledger, so E1 checks two
    independent records: registered = not parsed + crashed + evaluated."""
    count = {
        "proposed": len(rows),
        "not_parsed": sum(r["stage"] == "proposed" for r in rows),
        "crashed": sum(r["stage"] == "parsed" for r in rows),
        "evaluated": sum(r["stage"] == "evaluated" for r in rows),
        "passed_discovery": sum(r.get("verdict") == "PASS" for r in rows),
        "holdout_not_contradicted": sum(
            bool(r.get("holdout", {}).get("not_contradicted")) for r in rows
        ),
    }
    status = [ledger.trial(t.trial_id)["status"] for t in ledger.family(family)]
    led = {"registered": len(status), "failed": status.count("fail"),
           "completed": status.count("complete")}  # fmt: skip
    ok = (count["proposed"] == led["registered"]
          == count["not_parsed"] + count["crashed"] + count["evaluated"]
          and count["evaluated"] <= led["completed"])  # fmt: skip
    return count | {"ledger": led, "e1_counts_agree": ok}


def run(n: int, ledger: Ledger, out_root: Path, call=llm.call, panels=None, ref=reference) -> dict:
    """One run; ``call``, ``panels`` and ``ref`` are replaceable for tests."""
    feats, rets = (panels or panel.build())["bonds"]
    assert_no_look_ahead(feats, col="feature_available_at")
    grid = pd.DatetimeIndex(sorted(feats["decision_at"].unique()))
    grid = grid[grid <= rets["period_end"].max()]  # the last decision earns no return: untraded
    per = Periods(grid)
    run_id, call_key, hyps = generate(n, call)
    out = out_root / run_id
    items = [(f"{run_id}.h{i:02d}", h | {"generator_call": call_key}) for i, h in enumerate(hyps)]
    disc = per.discovery()
    _register(ledger, f"{run_id}.discovery", items, disc)
    rows = judge(ledger, items, feats, rets, disc, ref(disc), out / "validation")
    passed = [(f"{tid}.holdout", h) for tid, h in items if rows[tid].get("verdict") == "PASS"]
    if passed:
        hold = per.holdout()
        _register(ledger, f"{run_id}.holdout", passed, hold)
        h_rows = judge(ledger, passed, feats, rets, hold, ref(hold), out / "holdout")
        for tid, _ in passed:
            hr = h_rows[tid]
            # 36 months can catch a sign flip, not confirm an effect: "not contradicted" passes
            # about half of zero-skill strategies (ADR-0031), so it is not a confirmation.
            rows[tid.removesuffix(".holdout")]["holdout"] = {
                k: hr.get(k)
                for k in ("verdict", "sharpe_sqrt12", "ci95", "p_le_0", "T", "stop_reason")
            } | {"not_contradicted": (hr.get("sharpe_sqrt12") or 0) > 0}
    notes = critique(list(rows.values()), call)
    for tid, r in rows.items():
        r["critic_note"] = notes.get(tid)
    out.mkdir(parents=True, exist_ok=True)
    rows_l = list(rows.values())
    (out / "hypotheses.jsonl").write_text(
        "".join(json.dumps(r, default=str) + "\n" for r in rows_l)
    )
    f = {
        "run_id": run_id,
        "discovery": [str(disc[0].date()), str(disc[-2].date())],
        "holdout": [str(per.holdout_start.date()), str(per.holdout()[-2].date())],
        **funnel(rows_l, ledger, f"{run_id}.discovery"),
    }
    (out / "funnel.json").write_text(json.dumps(f, indent=1) + "\n")
    wb = [r for r in rows_l if r.get("holdout", {}).get("not_contradicted")]
    (out / "writeback.jsonl").write_text("".join(json.dumps(r, default=str) + "\n" for r in wb))
    return f


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--out", type=Path, default=Path("reports/p5"))
    ap.add_argument("--retry-failed", action="store_true", help="re-send a cached failed call")
    args = ap.parse_args(argv)
    call = partial(llm.call, retry_failed=args.retry_failed)
    print(json.dumps(run(args.n, Ledger(), args.out, call), indent=1))


if __name__ == "__main__":
    main()
