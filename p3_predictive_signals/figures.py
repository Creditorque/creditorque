"""Charts of the registered p3 results (descriptive; no fitting, no new trial).

Every chart reads stored outputs only: the out-of-fold predictions and the model and importance
summaries. SVGs are written with a fixed hash salt and no date, so a rerun on the same inputs
gives the same files.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.metrics import average_precision_score, precision_recall_curve  # noqa: E402

SURFACE, INK, INK_2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
# The reference is the yardstick, not a competitor: it gets a neutral grey; the two models take
# the first two categorical slots in fixed order.
COLOR = {"ref": "#8d8c86", "logit": "#2a78d6", "gbm": "#eb6834"}
NAME = {"ref": "naive history (reference)", "logit": "logit", "gbm": "GBM"}
MODELS = ("logit", "gbm")
REGIME_SPLIT = pd.Timestamp("2022-01-01", tz="UTC")
GROUP_NAME = {"history": "past events (24m)", "balance_sheet": "balance sheet", "size": "size",
              "maturity": "maturity wall", "refinancing": "refinancing cost", "rates": "rates",
              "market_access": "market access", "sector": "financial sector"}  # fmt: skip

plt.rcParams.update({
    "svg.hashsalt": "p3-figures", "font.size": 9, "axes.edgecolor": GRID,
    "axes.labelcolor": INK_2, "xtick.color": INK_2, "ytick.color": INK_2, "text.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "legend.frameon": False,
})  # fmt: skip


def _brier(y, p) -> float:
    return float(np.mean((np.asarray(p) - np.asarray(y)) ** 2))


def fold_skill(pred: pd.DataFrame) -> pd.DataFrame:
    """Brier skill of each model against the naive history, per test block."""
    rows = []
    for k, g in pred.groupby("fold"):
        ref = _brier(g["label"], g["ref"])
        rows.append({"fold": k, "start": g["decision_at"].min(), "rows": len(g),
                     **{m: 1 - _brier(g["label"], g[m]) / ref for m in MODELS}})  # fmt: skip
    return pd.DataFrame(rows)


def reliability(pred: pd.DataFrame, score: str, bins: int = 10) -> pd.DataFrame:
    """Mean prediction, observed rate and a 95 % binomial half-width per decile of ``score``."""
    dec = pd.qcut(pred[score].rank(method="first"), bins, labels=False)
    g = pred.groupby(dec).agg(
        pred_mean=(score, "mean"), rate=("label", "mean"), n=("label", "size")
    )
    g["half"] = 1.96 * np.sqrt(g["rate"] * (1 - g["rate"]) / g["n"])
    return g


def precision_at(pred: pd.DataFrame, score: str, share: float) -> float:
    """Event rate among the ``share`` of rows with the highest score (ties broken by row order)."""
    k = int(round(share * len(pred)))
    top = pred[score].rank(method="first", ascending=False) <= k
    return float(pred.loc[top, "label"].mean())


def pr_summary(pred: pd.DataFrame) -> dict:
    """Average precision and precision in the top 5 % and 10 % of scores, per score."""
    y = pred["label"].to_numpy()
    return {m: {"average_precision": float(average_precision_score(y, pred[m])),
                "precision_top5": precision_at(pred, m, 0.05),
                "precision_top10": precision_at(pred, m, 0.10)}
            for m in ("ref", *MODELS)}  # fmt: skip


def pr_chart(pred: pd.DataFrame):
    """Precision–recall curves; the horizontal line is the event rate (a random ranking)."""
    y = pred["label"].to_numpy()
    summ = pr_summary(pred)
    fig, ax = plt.subplots(figsize=(5.2, 4.2))
    for m in ("ref", *MODELS):
        p, r, _ = precision_recall_curve(y, pred[m])
        ax.plot(r, p, lw=2, color=COLOR[m], drawstyle="steps-post",
                label=f"{NAME[m]}  (AP {summ[m]['average_precision']:.3f})")  # fmt: skip
    base = float(y.mean())
    ax.axhline(base, color=INK_2, lw=1, ls="--")
    ax.text(0.01, base, f"event rate {base:.1%}", ha="left", va="top", color=INK_2)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 0.8)
    ax.set_xlabel("recall (share of events flagged)")
    ax.set_ylabel("precision (share of flags that are events)")
    ax.legend(loc="upper right")
    ax.set_title("Precision–recall on the test rows", loc="left", color=INK)
    fig.tight_layout()
    return fig


def skill_chart(model: dict, pred: pd.DataFrame):
    """Point Brier skill with its bootstrap 95 % interval, against both p2 yardsticks."""
    p2 = model["p2"]
    rows = [
        (
            f"{NAME[m]} vs past base rate",
            m,
            p2[m]["bss_vs_past_base_rate"],
            p2[m]["bss_vs_past_base_rate_ci"],
        )
        for m in MODELS
    ]
    rows += [(f"{NAME[m]} vs naive history", m, p2[m]["bss"], p2[m]["bss_ci"]) for m in MODELS]
    fig, ax = plt.subplots(figsize=(6.4, 2.6))
    for i, (_, m, v, (lo, hi)) in enumerate(rows):
        ax.plot([lo, hi], [i, i], color=COLOR[m], lw=2, solid_capstyle="round")
        ax.plot(v, i, "o", ms=7, color=COLOR[m], mec=SURFACE, mew=1.5)
        ax.annotate(f"{v:.3f}  [{lo:.3f}, {hi:.3f}]", (hi, i), xytext=(6, 0),
                    textcoords="offset points", va="center", color=INK_2)  # fmt: skip
    ax.axvline(0, color=INK_2, lw=1)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows])
    ax.set_xlim(-0.01, 0.16)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Brier skill score (above 0 = better than the yardstick)")
    years = f"{pred['decision_at'].min().year}–{pred['decision_at'].max().year}"
    ax.set_title(f"Out-of-sample skill, {len(pred):,} test rows, {years}", loc="left", color=INK)
    fig.tight_layout()
    return fig


def fold_chart(pred: pd.DataFrame):
    """Brier skill against the naive history per 4-decision test block."""
    f = fold_skill(pred)
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    for m in MODELS:
        ax.plot(f["start"], f[m], "-o", lw=2, ms=5, color=COLOR[m], mec=SURFACE, mew=1,
                label=NAME[m])  # fmt: skip
    ax.axhline(0, color=INK_2, lw=1)
    ax.axvline(REGIME_SPLIT, color=INK_2, lw=1, ls=":")
    ax.set_ylim(-0.06, 0.10)
    for x, text, ha in (
        (REGIME_SPLIT, "2016–2021 regime  ", "right"),
        (REGIME_SPLIT, "  2022–2026 regime", "left"),
    ):
        ax.text(x, -0.057, text, ha=ha, va="bottom", color=INK_2)  # fmt: skip
    last = f.iloc[-1]
    if last["rows"] < f["rows"].iloc[0]:
        note = f"last block: {last['rows']:,} rows (one decision)"
        ax.annotate(note, (last["start"], last["logit"]), xytext=(-10, 0), va="center",
                    textcoords="offset points", ha="right", color=INK_2, fontsize=8)  # fmt: skip
    ax.set_ylabel("Brier skill vs naive history")
    ax.set_xlabel("test block start (each block: 4 quarterly decisions)")
    ax.legend(loc="upper left", ncols=2)
    ax.set_title(f"Skill by test block ({len(f)} walk-forward folds)", loc="left", color=INK)
    fig.tight_layout()
    return fig


def calibration_chart(pred: pd.DataFrame):
    """Observed event rate against mean prediction, per decile of each score."""
    fig, ax = plt.subplots(figsize=(4.8, 4.4))
    hi = 0.45
    ax.plot([0, hi], [0, hi], color=INK_2, lw=1, ls="--", label="perfect calibration")
    for m in ("ref", *MODELS):
        r = reliability(pred, m)
        ax.errorbar(r["pred_mean"], r["rate"], yerr=r["half"], fmt="-o", lw=2, ms=5,
                    color=COLOR[m], mec=SURFACE, mew=1, elinewidth=1, capsize=0,
                    label=NAME[m])  # fmt: skip
    ax.set_xlim(0, hi)
    ax.set_ylim(0, hi)
    ax.set_aspect("equal")
    ax.set_xlabel("mean predicted probability (decile of the score)")
    ax.set_ylabel("observed event rate (95 % interval)")
    ax.legend(loc="upper left")
    ax.set_title("Calibration on the test rows", loc="left", color=INK)
    fig.tight_layout()
    return fig


def decile_chart(model: dict):
    """Observed event rate by score decile: how well each score ranks issuers."""
    rates = model["decile_event_rate"]
    base = model["event_rate_test"]
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    x, w = np.arange(10), 0.27
    for j, m in enumerate(("ref", *MODELS)):
        ax.bar(x + (j - 1) * w, rates[m], width=w - 0.04, color=COLOR[m], label=NAME[m])
    ax.axhline(base, color=INK_2, lw=1, ls="--")
    ax.text(-0.5, base, f"test event rate {base:.1%}", va="bottom", color=INK_2)
    for m, dx in (("gbm", w),):
        for i in (0, 9):
            ax.annotate(f"{rates[m][i]:.0%}", (i + dx, rates[m][i]), xytext=(0, 3),
                        textcoords="offset points", ha="center", color=INK)  # fmt: skip
    ax.set_xticks(x, [str(i + 1) for i in x])
    ax.set_xlabel("score decile (1 = lowest predicted probability)")
    ax.set_ylabel("observed event rate")
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left")
    ax.set_title("Event rate by score decile", loc="left", color=INK)
    fig.tight_layout()
    return fig


def importance_chart(imp: dict):
    """Rise in Brier score when a feature group is shuffled, per model (groups only)."""
    units = {m: {u["unit"]: u for u in imp["models"][m]["units"] if u["kind"] == "group"}
             for m in MODELS}  # fmt: skip
    order = sorted(units["gbm"], key=lambda g: units["gbm"][g]["d_brier"])
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.4), sharey=True, sharex=True)
    for ax, m in zip(axes, ("gbm", "logit"), strict=True):
        y = np.arange(len(order))
        v = np.array([units[m][g]["d_brier"] for g in order])
        lo, hi = np.array([units[m][g]["d_brier_range"] for g in order]).T
        ax.barh(y, v, height=0.6, color=COLOR[m])
        ax.errorbar(v, y, xerr=[v - lo, hi - v], fmt="none", ecolor=INK, elinewidth=1)
        for i, g in enumerate(order):
            u = units[m][g]
            rise = 0.0 if abs(u["d_brier"]) < 5e-5 else u["d_brier"]  # no "-0.0000"
            ax.annotate(f"{rise:.4f}  {u['folds_positive']}/{u['folds']}",
                        (max(v[i], hi[i], 0), i), xytext=(4, 0), textcoords="offset points",
                        va="center", color=INK_2, fontsize=8)  # fmt: skip
        ax.axvline(0, color=INK_2, lw=1)
        ax.grid(axis="y", visible=False)
        ax.set_title(NAME[m], loc="left", color=INK)
        ax.set_xlabel("rise in Brier score when shuffled")
    axes[0].set_yticks(np.arange(len(order)), [GROUP_NAME.get(g, g) for g in order])
    axes[0].set_xlim(right=0.022)
    fig.suptitle("Permutation importance by feature group (label: rise, folds above 0)",
                 x=0.01, ha="left", color=INK)  # fmt: skip
    fig.tight_layout()
    return fig


def render(pred: pd.DataFrame, model: dict, imp: dict, out: Path) -> list[str]:
    """Write every chart to ``out`` as SVG; returns the file names."""
    out.mkdir(parents=True, exist_ok=True)
    charts = {
        "skill.svg": skill_chart(model, pred),
        "skill_by_fold.svg": fold_chart(pred),
        "calibration.svg": calibration_chart(pred),
        "deciles.svg": decile_chart(model),
        "precision_recall.svg": pr_chart(pred),
        "importance.svg": importance_chart(imp),
    }
    for name, fig in charts.items():
        fig.savefig(out / name, format="svg", metadata={"Date": None})
        plt.close(fig)
    return list(charts)
