"""Agent-labelled reference set for choosing the p3 classifier (ADR-0023).

``draw`` takes 150 LLM-route filings stratified by route; ``label`` asks two models (Opus,
Fable) through ``claude -p`` for event / not_event / unclear on the same excerpt the
classifiers see; ``agree`` keeps a label where both agree; ``score`` gives precision and recall
of a candidate against it. Texts and labels stay in ``data/``; reports carry counts only.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from common import llm
from p2_research_validation.stats import wilson
from p3_predictive_signals import labels as L

SEED = 20261120
SIZE = 150
LABELLERS = ("opus", "fable")
TASK = "p3_reference_label"
VERSION = "1"
LABELS = ("event", "not_event", "unclear")

GUIDE = """You label text from one SEC Form 8-K filing: does it announce a redemption, call or \
tender offer for debt securities (notes, bonds or debentures) of the filing company or a \
subsidiary?

event      - the filing announces that such debt is being or will be redeemed or called (in \
full or in part, conditional or not), or announces a tender or exchange offer for it, or the \
results or expiry of such an offer.
not_event  - it concerns only preferred or common stock, a share buyback, repayment or \
amendment of a bank loan or credit facility, a new debt issue with no redemption or tender of \
existing debt, or redemption terms in a description of securities (an indenture, a prospectus \
summary, the terms of newly issued notes).
unclear    - the text shown is not enough to decide.

Judge only from the text. Do not use knowledge of the company or of later events. Quote, word \
for word, the shortest sentence that decides it (at most 40 words), or nothing if none does. \
Give one short reason in "note"."""

TEMPLATE = "Filing text:\n{text}"

# Candidates, cheapest first (ADR-0023); the first that clears both bars is chosen.
CLAUDE_CANDIDATES = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5"}
ORDER = ("jev", "haiku", "sonnet")
MIN_PRECISION, MIN_RECALL = 0.9, 0.85
JEV_TASK = "p3_jev_event"
JEV_THRESHOLD = 0.5  # p_yes at or above is an event; fixed before any result (ADR-0023)
JEV_INSTRUCTIONS = ("The state is text from one SEC Form 8-K filing. Does it announce a "
                    "redemption, call or tender offer for debt securities (notes, bonds or "
                    "debentures) of the filing company or a subsidiary?")  # fmt: skip
JEV_CRITERIA = {
    "true": "It announces that such debt is being or will be redeemed or called (in full or in "
            "part, conditional or not), or a tender or exchange offer for it, or the results "
            "or expiry of such an offer.",
    "false": "It concerns only preferred or common stock, a share buyback, a bank loan or "
             "credit facility, a new debt issue with no redemption or tender of existing debt, "
             "or redemption terms in a description of securities.",
}  # fmt: skip

SCHEMA = {
    "type": "object",
    "properties": {
        "label": {"type": "string", "enum": list(LABELS)},
        "quote": {"type": "string"},
        "note": {"type": "string"},
    },
    "required": ["label", "quote", "note"],
    "additionalProperties": False,
}


def draw(c: pd.DataFrame, size: int = SIZE, seed: int = SEED) -> pd.DataFrame:
    """``size`` LLM-route filings (one row per accn), stratified in proportion to ``group``;
    the largest remainders take the rounding slack so the total is exactly ``size``."""
    pool = c[c["group"].str.startswith("llm:")].drop_duplicates("accn")
    share = pool["group"].value_counts().sort_index() * size / len(pool)
    n = share.astype(int)
    n[(share - n).sort_values(ascending=False, kind="stable").index[: size - n.sum()]] += 1
    parts = [pool[pool["group"] == g].sample(k, random_state=seed) for g, k in n.items()]
    return pd.concat(parts).sample(frac=1, random_state=seed).reset_index(drop=True)


def label(rows: pd.DataFrame, texts: list[str], model: str, workers: int = 4,
          limits: list[int] | None = None) -> pd.DataFrame:  # fmt: skip
    """One ``claude -p`` call per filing with ``model``; columns accn, label, quote, note, ok.
    ``limits`` gives the excerpt length per filing (default ``labels.LLM_CHARS``)."""
    cache = llm.load_cache(TASK)

    def one(i: int) -> dict:
        r = rows.iloc[i]
        x = L.llm_text(texts[i], limits[i] if limits else L.LLM_CHARS)
        res = llm.call(TASK, VERSION, GUIDE, TEMPLATE.format(text=x), SCHEMA,
                       input_ref=f"{r['accn']}:{model}", model=model, cache=cache)  # fmt: skip
        o = res.output or {}
        return {"accn": r["accn"], "label": o.get("label", "unclear") if res.ok else "unclear",
                "quote": o.get("quote"), "note": o.get("note"), "ok": res.ok}  # fmt: skip

    with ThreadPoolExecutor(workers) as ex:
        return pd.DataFrame(list(ex.map(one, range(len(rows)))))


def agree(a: pd.Series, b: pd.Series) -> pd.Series:
    """Reference label: ``event`` or ``not_event`` where both agree, else ``unclear``."""
    same = (a.values == b.values) & (a.values != "unclear")
    return pd.Series(["unclear"] * len(a), index=a.index).where(~same, a)


def score(ref: pd.Series, pred: pd.Series) -> dict:
    """Precision and recall of ``pred`` (bool) for ``event`` on rows where ``ref`` is agreed."""
    keep = ref != "unclear"
    y, p = (ref[keep] == "event"), pred[keep].astype(bool)
    tp, fp, fn = int((y & p).sum()), int((~y & p).sum()), int((y & ~p).sum())
    out = {"scored": int(keep.sum()), "events": int(y.sum()), "tp": tp, "fp": fp, "fn": fn}
    for name, k, n in (("precision", tp, tp + fp), ("recall", tp, tp + fn)):
        lo, hi = wilson(k, n)
        out[name] = round(k / n, 3) if n else None
        out[f"{name}_ci"] = [round(lo, 3), round(hi, 3)]
    return out


def choose(scores: dict[str, dict]) -> str:
    """The cheapest candidate with precision >= 0.9 and recall >= 0.85, else ``claude -p``."""
    for name in ORDER:
        sc = scores.get(name) or {}
        if (sc.get("precision") or 0) >= MIN_PRECISION and (sc.get("recall") or 0) >= MIN_RECALL:
            return name
    return "claude-p-sonnet"


_TYPO = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"'})


def quote_reason(quote: str, text: str) -> str:
    """Why a quote passes or fails ``labels.quote_found``: ok, empty, over_limit (more than
    ``MAX_QUOTE_WORDS`` words), typographic (verbatim once curly quotes are made straight), or
    not_verbatim. A diagnosis only; it does not change any label."""
    q = L._norm(quote or "")
    if not q:
        return "empty"
    if len(q.split()) > L.MAX_QUOTE_WORDS:
        return "over_limit"
    if q in L._norm(text):
        return "ok"
    if L._norm(quote.translate(_TYPO)) in L._norm(text.translate(_TYPO)):
        return "typographic"
    return "not_verbatim"


# Audit of the final labels (ADR-0021, ADR-0022): strata and sizes, same seed for every draw.
AUDIT = {"rule": 15, "jev_pos": 15, "jev_neg": 30, "filtered": 30, "recall": 30}
RECALL_CHARS = 12_000  # a non-candidate has no phrase to centre on: the start, twice as long
RECALL_ITEMS = r"\b(?:8\.01|7\.01)\b"
RECALL_DAYS = 92  # "the following 3 months"


def recall_stratum(index: pd.DataFrame, candidate_accns: set[str]) -> pd.DataFrame:
    """Item 8.01 or 7.01 8-Ks followed within ``RECALL_DAYS`` by a 424B2 or 424B5 of the same
    issuer; column ``candidate`` marks those the full-text search found."""
    k = index[(index["form"] == "8-K") & index["items"].fillna("").str.contains(RECALL_ITEMS)]
    p = index.loc[index["form"].isin(["424B2", "424B5"]), ["cik", "filed"]]
    m = k[["cik", "accn", "filed"]].merge(p.rename(columns={"filed": "pf"}), on="cik")
    near = (m["pf"] > m["filed"]) & (m["pf"] <= m["filed"] + pd.Timedelta(days=RECALL_DAYS))
    s = k[k["accn"].isin(set(m.loc[near, "accn"]))].drop_duplicates("accn").copy()
    s["candidate"] = s["accn"].isin(candidate_accns)
    return s.sort_values("accn").reset_index(drop=True)


def audit_draw(c: pd.DataFrame, jev: pd.DataFrame, stratum: pd.DataFrame,
               seed: int = SEED) -> pd.DataFrame:  # fmt: skip
    """The audit sample: columns stratum, cik, accn, docs (``None`` for the recall stratum,
    whose documents are found later). ``c`` carries ``group``; pools are sorted by accn first."""
    one = c.drop_duplicates("accn").sort_values("accn")
    jv = jev[jev["ok"]].sort_values("accn")
    pools = {
        "rule": one[one["group"] == "rule"], "jev_pos": jv[jv["is_event"]],
        "jev_neg": jv[~jv["is_event"]], "filtered": one[one["group"] == "filtered"],
        "recall": stratum[~stratum["candidate"]].assign(docs=None),
    }  # fmt: skip
    parts = [pools[k].sample(min(n, len(pools[k])), random_state=seed).assign(stratum=k)
             for k, n in AUDIT.items()]  # fmt: skip
    return pd.concat(parts)[["stratum", "cik", "accn", "docs"]].reset_index(drop=True)


def _share(k: int, n: int) -> dict:
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "share": round(k / n, 3) if n else None,
            "ci": [round(max(lo, 0.0), 3), round(min(hi, 1.0), 3)]}  # fmt: skip


def audit_score(s: pd.DataFrame, stratum_size: int, stratum_events: int) -> dict:
    """Expectations L1, L2 (the gate) and L4, Jev's miss share, and recall in the stratum.

    ``s`` has ``stratum`` and ``ref`` (``agree`` of the two agents). A positive counts as right
    only when both agents say event; for the negative strata an agreed event is a miss and a
    disagreement is reported beside it. Recall = stratum events found / (found + missed), where
    missed = miss share x non-candidates in the stratum, its interval from the share's.
    """

    def k(st, lab):
        return int(((s["stratum"] == st) & (s["ref"] == lab)).sum())

    def n(st):
        return int((s["stratum"] == st).sum())

    rule, pos = (
        _share(k("rule", "event"), n("rule")),
        _share(k("rule", "event") + k("jev_pos", "event"), n("rule") + n("jev_pos")),
    )
    out = {
        "by_stratum": {st: s.loc[s["stratum"] == st, "ref"].value_counts().to_dict()
                       for st in AUDIT},
        "L1_rule_precision": rule | {"held": rule["k"] == rule["n"]},
        "jev_precision": _share(k("jev_pos", "event"), n("jev_pos")),
        "L2_gate_precision": pos | {"held": (pos["share"] or 0) >= 0.9},
        "jev_neg_missed": _share(k("jev_neg", "event"), n("jev_neg"))
        | {"disagreed": k("jev_neg", "unclear")},
        "L4_filtered_events": _share(k("filtered", "event"), n("filtered"))
        | {"disagreed": k("filtered", "unclear"), "held": k("filtered", "event") <= 2},
    }  # fmt: skip
    miss = _share(k("recall", "event"), n("recall"))
    est = [round(x * stratum_size) for x in (miss["share"] or 0, *miss["ci"])]

    def rec(m):
        return round(stratum_events / (stratum_events + m), 3) if stratum_events + m else None

    out["recall_stratum"] = {
        "non_candidates": stratum_size, "candidate_events": stratum_events,
        "missed_share": miss | {"disagreed": k("recall", "unclear")},
        "missed_estimate": est[0], "missed_ci": est[1:],
        "recall": rec(est[0]), "recall_ci": [rec(est[2]), rec(est[1])],
    }  # fmt: skip
    return out
