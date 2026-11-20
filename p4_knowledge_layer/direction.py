"""Direction labels of covenant amendments for thesis v3 (ADR-0018).

Every extracted ``covenant_amendment`` item gets one label, ``distress``, ``routine`` or
``unclear``, from one LLM call on a masked excerpt: ``CONTEXT`` characters either side of the
item's quote, with the issuer's names, tickers and defined terms replaced and years shifted
(``mask.Masker``). The label rests only on the document the item came from, so it is known when
the document is (point in time); the model's memory of the issuer is the remaining risk, which
masking reduces and does not remove (ADR-0016).

The pilot labels ``PILOT_N`` items drawn at random from the 28 issuers that are neither the
event nor the control issuer, so a prompt revised after the pilot is not revised on their items.
Labels stay in ``data/p4`` with the reasons; reports carry counts only.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from common import llm
from common.store import data_root
from p4_knowledge_layer import mask
from p4_knowledge_layer.prompts import amendment_direction as D

CONTEXT = 400  # characters each side, as in the precision sheet (ADR-0014)
PILOT_N = 20
SEED = 20261120
TYPE = "covenant_amendment"
SPAN = ["doc_id", "char_start", "char_end", "predicate"]


def labels_path(name: str = "amendment_direction"):
    return data_root() / "p4" / f"{name}.parquet"


def amendments(items: pd.DataFrame) -> pd.DataFrame:
    """The extracted covenant-amendment items, with the span key of their facts."""
    a = items[(items["kind"] == "events") & (items["type"] == TYPE)]
    a = a.assign(doc_id=a["accn"], predicate=f"event:{TYPE}")
    if a.duplicated(SPAN).any():
        raise ValueError("amendment items: source span not unique")
    return a.sort_values(SPAN).reset_index(drop=True)


def pilot_rows(a: pd.DataFrame, exclude_ciks) -> pd.DataFrame:
    pool = a[~a["cik"].isin(list(exclude_ciks))]
    return pool.sample(min(PILOT_N, len(pool)), random_state=SEED)


def excerpt(text: str, start: int, end: int, m: mask.Masker) -> str:
    raw = f"{text[max(0, start - CONTEXT) : start]} >>> {text[start:end]} <<< "
    out = m(raw + text[end : end + CONTEXT])
    if m.residual(out):
        raise ValueError("identifier left in a masked excerpt")
    return out


def classify(rows: pd.DataFrame, excerpts: list[str], workers: int = 4,
             retry_failed: bool = False) -> pd.DataFrame:  # fmt: skip
    """One call per row (cache first). Returns the span key, cik, label, reason and call key;
    a failed call is labelled ``failed`` and counted, never guessed."""
    cache = llm.load_cache(D.TASK)

    def one(args):
        r, ex = args
        ref = f"{r['cik']}/{r['accn']}#{r['char_start']}"
        return llm.call(D.TASK, D.VERSION, D.SYSTEM, D.TEMPLATE.format(excerpt=ex), D.SCHEMA,
                        ref, cache=cache, retry_failed=retry_failed)  # fmt: skip

    recs = rows.to_dict("records")
    with ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(one, zip(recs, excerpts, strict=True)))
    return pd.DataFrame([
        {**{k: r[k] for k in SPAN}, "cik": r["cik"], "form": r["form"],
         "direction": x.output["direction"] if x.ok else "failed",
         "reason": x.output["reason"] if x.ok else x.error,
         "call_key": x.key, "cached": x.cached, "template_version": D.VERSION}
        for r, x in zip(recs, res, strict=True)
    ])  # fmt: skip


def attach(facts: pd.DataFrame, labels: pd.DataFrame) -> pd.DataFrame:
    """Add ``direction`` to the facts on the source span. Every amendment fact must have a
    label and no label may be a failed call; other facts get None (the rule reads amendments
    only)."""
    if (labels["direction"] == "failed").any():  # never let a failed call drop a falsifier
        raise ValueError("failed direction calls: rerun --step direction --retry-failed")
    out = facts.merge(labels[SPAN + ["direction"]], on=SPAN, how="left")
    if out.loc[out["predicate"] == f"event:{TYPE}", "direction"].isna().any():
        raise ValueError("a covenant-amendment fact has no direction label")
    return out
