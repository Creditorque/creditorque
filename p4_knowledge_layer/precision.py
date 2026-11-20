"""Precision of the extraction on a labelled sample (design 05 §8, L09 §3, ADR-0014).

``sample`` draws a fixed random sample of kept items per kind from issuers the template was not
tuned on (not the pilot five) and writes a labelling sheet with the quote and the text around
it. Two labellers who did not tune the template (independent LLM agents, ADR-0014) each write a
labels file from the sheet and ``GUIDE``. ``combine`` keeps a label where both agree and marks a
disagreement ``unclear``; ``score`` reports precision per kind with a Wilson 95 % interval and
the labellers' agreement. Sheets stay in ``data/`` (they hold
filing text); only counts go to ``reports/``.
"""

from __future__ import annotations

import json
import math

import pandas as pd

from common.store import data_root
from p4_knowledge_layer import issuers

PER_KIND = 30  # L09 §4: 30 labels already bound precision to about ±10 points; see design §8
SEED = 20261120
CONTEXT = 400  # characters shown on each side of the quote
LABELS = ("correct", "wrong", "unclear")
FIELDS = {
    "metrics": ["name", "value", "unit", "period_end"],
    "debt_instruments": ["description", "coupon_pct", "maturity_year", "amount_usd_millions",
                         "secured"],
    "commitments": ["statement", "metric", "target_value", "deadline"],
    "events": ["type", "date", "description"],
}  # fmt: skip


GUIDE = """Label each row of the sheet: is the extracted item correct?

correct  - every field in "extracted" is what the text says: the right kind of item, the right
           metric name or event type, the number equal to the one in the text after unit
           conversion (thousands, millions, billions; rounding allowed), the right period or
           date, and the quote supports it. A null field is fine if the text does not state it.
wrong    - any stated field is wrong: wrong number or unit, wrong period or year column, wrong
           metric name (e.g. operating cash flow called free cash flow), wrong event type,
           a value computed (midpoint, sum) rather than stated, a forecast taken as a reported
           figure, or the item is not about the issuer's own credit.
unclear  - the context shown is not enough to decide.

Judge only from "quote" and "context" (the quote is between >>> and <<<). Do not use any
knowledge of the company or of later events. Write one short reason in "note" for every
"wrong" or "unclear"."""


def sheet_path():
    return data_root() / "p4" / "labels" / "sample.csv"


def draw(items: pd.DataFrame, pilot_ciks, per_kind: int = PER_KIND, seed: int = SEED):
    """``per_kind`` items of each kind, uniformly at random, excluding the pilot issuers."""
    pool = items[~items["cik"].isin(list(pilot_ciks))]
    parts = [g.sample(min(per_kind, len(g)), random_state=seed) for _, g in pool.groupby("kind")]
    return pd.concat(parts).sample(frac=1, random_state=seed)  # shuffled: kinds interleaved


def _fields(r) -> str:
    out = {}
    for k in FIELDS[r["kind"]]:
        v = r[k]
        if v is None or (isinstance(v, float) and math.isnan(v)):
            continue
        out[k] = v.item() if hasattr(v, "item") else v
    return json.dumps(out, default=str)


def write_sheet(sample: pd.DataFrame, texts: dict[str, str]) -> pd.DataFrame:
    rows = []
    for i, r in enumerate(sample.itertuples(index=False), 1):
        r = r._asdict()
        t = texts[r["accn"]]
        a, b = int(r["char_start"]), int(r["char_end"])
        ctx = f"{t[max(0, a - CONTEXT) : a]} >>> {t[a:b]} <<< {t[b : b + CONTEXT]}"
        rows.append({
            "n": i, "kind": r["kind"], "form": r["form"], "period": r["report_date"],
            "extracted": _fields(r), "quote": r["quote"], "context": " ".join(ctx.split()),
            "value_in_quote": r["value_in_quote"], "label": "", "note": "",
            "accn": r["accn"], "char_start": a,
        })  # fmt: skip
    df = pd.DataFrame(rows)
    sheet_path().parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(sheet_path(), index=False, encoding="utf-8-sig")
    return df


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion (L09 §3)."""
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    centre = p + z * z / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((centre - half) / (1 + z * z / n), (centre + half) / (1 + z * z / n))


def labels_path(who: str):
    return sheet_path().parent / f"labels_{who}.csv"


def _labels(df: pd.DataFrame) -> pd.Series:
    lab = df.set_index("n")["label"].fillna("").astype(str).str.strip().str.lower()
    bad = sorted(set(lab) - set(LABELS) - {""})
    if bad:
        raise ValueError(f"labels must be one of {LABELS}: found {bad}")
    return lab


def combine(sheet: pd.DataFrame, a: pd.DataFrame, b: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    """Sheet with the agreed label (a disagreement becomes ``unclear``) and the share of rows
    on which the two labellers gave the same label."""
    la, lb = (_labels(x).reindex(sheet["n"]).fillna("") for x in (a, b))
    out = sheet.copy()
    out["label"] = [x if x == y else "unclear" for x, y in zip(la, lb, strict=True)]
    return out, float((la.values == lb.values).mean())


def score(sheet: pd.DataFrame) -> pd.DataFrame:
    """Precision per kind and overall; ``unclear`` and blank labels are counted, not scored."""
    lab = sheet["label"].fillna("").astype(str).str.strip().str.lower()
    rows = []
    for kind, g in [*sheet.groupby("kind"), ("all", sheet)]:
        lg = lab[g.index]
        k, n = int((lg == "correct").sum()), int(lg.isin(["correct", "wrong"]).sum())
        lo, hi = wilson(k, n)
        rows.append({"kind": kind, "labelled": n, "correct": k,
                     "precision": round(k / n, 3) if n else None, "wilson_lo": round(lo, 3),
                     "wilson_hi": round(hi, 3), "unclear": int((lg == "unclear").sum()),
                     "blank": int((lg == "").sum())})  # fmt: skip
    return pd.DataFrame(rows)


def pilot_ciks() -> set[int]:
    return set(issuers.pilot(issuers.load_issuers())["cik"].astype(int))
