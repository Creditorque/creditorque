"""p1 v0: quintile long–short on both return plans, every trial judged by p2.

    uv run python -m p1_systematic_credit.run            # panels from cache if present
    uv run python -m p1_systematic_credit.run --refresh  # rebuild panels from common tables

Families (all registered and closed before any trial runs; Design 03 §7):
  p1_<plan>_composite  8 variants: winsorize 1 % / 2.5 % × sector-neutral on/off × momentum skip
  p1_<plan>_groups     4 trials: each factor group alone (baseline settings)
for plan in {bonds, planc}. Writes p2 reports to reports/p1/validation/ and the p1 summary to
reports/p1/summary.md.
"""

from __future__ import annotations

import argparse
import itertools
from pathlib import Path

import numpy as np
import pandas as pd

from p1_systematic_credit import backtest, data, panel, scoring
from p2_research_validation import stats as st
from p2_research_validation.evaluate import evaluate_strategy
from p2_research_validation.ledger import Ledger
from p2_research_validation.report import write_report

OUT = Path("reports/p1")
MODULE = "p1_systematic_credit"
GROUP_NAMES = ("value", "quality", "momentum", "low_risk")


def trials() -> list[tuple[str, str, str, scoring.Spec]]:
    """(plan, family, trial_id, spec) for every pre-declared trial, in registration order."""
    out = []
    for plan in panel.PLANS:
        fam = f"p1_{plan}_composite"
        for w, sn, sk in itertools.product((0.01, 0.025), (True, False), (True, False)):
            tid = f"{fam}.w{w:g}_sn{int(sn)}_sk{int(sk)}"
            out.append((plan, fam, tid, scoring.Spec(w, sn, sk)))
        fam = f"p1_{plan}_groups"
        for g in GROUP_NAMES:
            out.append((plan, fam, f"{fam}.{g}", scoring.Spec(groups=(g,))))
    return out


def _hypothesis(plan: str, spec: scoring.Spec) -> str:
    what = "composite" if len(spec.groups) > 1 else f"{spec.groups[0]} group"
    src = "real bond excess returns" if plan == "bonds" else "plan C modelled returns"
    return (
        f"Q5 − Q1 of the {what} earns a positive net return on {src} "
        f"(winsor {spec.winsor:g}, sector-neutral {spec.sector_neutral}, skip {spec.skip_month})"
    )


def register_all(ledger: Ledger, grids: dict) -> None:
    known = {e["trial_id"] for e in ledger.events()}
    for plan, fam, tid, spec in trials():
        if tid not in known:
            g = grids[plan]
            ledger.register(
                fam,
                MODULE,
                _hypothesis(plan, spec),
                params={"plan": plan, **spec.__dict__, "one_way_bps": backtest.ONE_WAY_BPS},
                data_range=(str(g[0].date()), str(g[-1].date())),
                trial_id=tid,
            )
    for fam in sorted({t[1] for t in trials()}):
        if not ledger.family_closed(fam):
            ledger.close_family(fam)


def run_trial(plan, spec, feats, rets, grid):
    sc = scoring.score(feats, plan, spec)
    sc = sc[sc["score"].notna()]
    q = scoring.quintiles(sc)
    f = sc.merge(feats[["decision_at", "cik", "feature_available_at"]], on=["decision_at", "cik"])
    f = f.rename(columns={"cik": "entity_id"})
    res = backtest.run(sc, q, rets, f, grid)
    return res, sc, q


def _md_table(t: pd.DataFrame) -> str:
    def cell(v):
        if isinstance(v, float):
            return "—" if np.isnan(v) else f"{v:.2f}"
        return str(v)

    head = "| " + " | ".join(t.columns) + " |"
    sep = "|" + "---|" * len(t.columns)
    body = ["| " + " | ".join(cell(v) for v in r) + " |" for r in t.itertuples(index=False)]
    return "\n".join([head, sep, *body])


def _ann_sharpe(r: pd.Series) -> float:
    return st.annualize(st.sharpe(r.dropna()), 12)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--refresh", action="store_true")
    args = ap.parse_args(argv)
    panels = panel.build(refresh=args.refresh)
    grids = {}
    for plan, (feats, rets) in panels.items():
        assert not feats.duplicated(["decision_at", "cik"]).any()
        assert not rets.duplicated(["period_end", "cik"]).any()
        grids[plan] = pd.DatetimeIndex(sorted(feats["decision_at"].unique()))
    members = data.universe()
    refs = {plan: data.reference_universe(members, grids[plan][:-1]) for plan in panels}
    if "bonds" in refs:  # bond plan: only issuers with a linked bond CUSIP are eligible
        linked = set(panel.store.read_table("issuer_cusip_map")["cik"])
        refs["bonds"] = refs["bonds"][refs["bonds"]["entity_id"].isin(linked)]

    ledger = Ledger()
    register_all(ledger, grids)

    results = {}
    for _pass in (1, 2):  # pass 1 completes every trial; pass 2 judges with full families
        for plan, _fam, tid, spec in trials():
            feats, rets = panels[plan]
            if tid not in results:
                results[tid] = run_trial(plan, spec, feats, rets, grids[plan])
            res, sc, q = results[tid]
            ev = evaluate_strategy(res, tid, ledger, refs[plan])
            if _pass == 2:
                write_report(ev, OUT / "validation")
                results[tid] = (res, sc, q, ev)
    write_summary(results, panels, grids)


def write_summary(results, panels, grids) -> None:
    rows, quint = [], []
    for plan, fam, tid, _spec in trials():
        res, sc, q, ev = results[tid]
        feats, rets = panels[plan]
        m = ev.metrics
        gross, net = res.gross_returns, res.returns
        cost = gross - net
        qr = backtest.quintile_returns(q, sc, rets, grids[plan])
        rows.append(
            {
                "plan": plan,
                "trial": tid.split(".", 1)[1],
                "family": fam.split("_", 2)[2],
                "verdict": ev.verdict.verdict,
                "net SR": m["sharpe_ann_sqrt_q"],
                "gross SR": _ann_sharpe(gross),
                "2x cost SR": _ann_sharpe(gross - 2 * cost),
                "net ret %/yr": 1200 * net.mean(),
                "DSR": m["dsr"],
                "DSR project": m["dsr_project"],
                "PBO": m["pbo"] if m["pbo"] is not None else m["pbo_status"],
                "turnover/yr": m["turnover_ann"],
                "missing ret": backtest.missing_return_share(res.weights, rets, grids[plan]),
                "names/leg": res.weights.groupby("decision_at").size().median() / 2,
                "T": m["T"],
            }
        )
        if tid.endswith("w0.01_sn1_sk1") or "groups" in fam:
            quint.append((plan, tid.split(".", 1)[1], (1200 * qr.mean()).round(2).to_dict()))
    t = pd.DataFrame(rows)
    lines = [
        "# p1 v0 — quintile long–short on two return plans",
        "",
        "Generated by `uv run python -m p1_systematic_credit.run`. Each row is a ledger trial",
        "judged by p2 (reports in `validation/`). Net = after costs of 30 bps one way (1×);",
        "Sharpe ratios annualized with √12. Q5 − Q1, equal weight, monthly rebalance.",
        "",
        "- **bonds**: real bond excess returns over duration-matched Treasuries, issuer-level,",
        "  from the Open Source Bond Asset Pricing panel (see docs/data_sources.md), "
        f"{grids['bonds'][0]:%Y-%m} to {grids['bonds'][-1]:%Y-%m}.",
        "- **planc**: modelled returns (ADR-0010), a pipeline demonstration, not bond returns, "
        f"{grids['planc'][0]:%Y-%m} to {grids['planc'][-1]:%Y-%m}.",
        "",
        _md_table(t),
        "",
        "## Mean return by quintile (% per year, equal weight; Q5 = best score)",
        "",
    ]
    for plan, trial, d in quint:
        lines.append(f"- {plan} {trial}: " + ", ".join(f"{k} {v:.2f}" for k, v in d.items()))
    lines += ["", "## Plan C as a proxy for bond returns (ADR-0010 'wrong if', ADR-0011)", ""]
    lines += proxy_check(results, panels)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.md").write_text("\n".join(lines) + "\n")
    t.to_csv(OUT / "summary.csv", index=False)
    print("\n".join(lines))


def proxy_check(results, panels) -> list[str]:
    """Does plan C behave like bond returns? Cross-sectional dispersion per month, issuer-month
    correlation where both exist, and correlation of the baseline composite long–short."""
    (_, rb), (_, rc) = panels["bonds"], panels["planc"]
    disp = {
        k: r.groupby("period_end")["ret"].std().median() for k, r in (("bonds", rb), ("planc", rc))
    }
    both = rb.merge(rc, on=["period_end", "cik"], suffixes=("_b", "_c"))
    xs = both.groupby("period_end").apply(
        lambda g: g["ret_b"].rank().corr(g["ret_c"].rank()), include_groups=False
    )
    base = "w0.01_sn1_sk1"
    lb = results[f"p1_bonds_composite.{base}"][0].returns
    lc = results[f"p1_planc_composite.{base}"][0].returns
    j = pd.concat([lb, lc], axis=1, keys=["b", "c"]).dropna()
    same_sign = np.sign(lb.mean()) == np.sign(lc.reindex(lb.index).mean())
    return [
        f"- Median cross-sectional std of monthly issuer returns: bonds {disp['bonds']:.4f}, "
        f"plan C {disp['planc']:.4f}.",
        f"- Mean monthly rank correlation of issuer returns where both exist "
        f"({len(both):,} issuer-months): {xs.mean():.2f}.",
        f"- Baseline composite long–short, correlation over {len(j)} common months: "
        f"{j['b'].corr(j['c']):.2f}; same sign of mean net return over the bond period: "
        f"{'yes' if same_sign else 'no'}.",
    ]


if __name__ == "__main__":
    main()
