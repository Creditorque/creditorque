"""L0 Mock World: a synthetic credit universe with two planted causes and pure noise.

Design 08 §4. Each issuer has a quarterly net leverage that follows a random walk. Ratings
react to published financials: the downgrade hazard in quarter q is
``logistic(a + b * Δleverage over the 4 quarters to q-1)`` with b > 0, the planted cause, and a
quarter-q downgrade falls after quarter q-1's financials are published and before q ends. So
the cause is always public before its effect. Ten more fields follow independent random walks
of the same scale and affect nothing: the decoys. Optionally each issuer also has a fixed
effect on its hazard that no field explains (``issuer_sd``, off by default).

The second cause is an event (ADR-0038). Three macro themes each have ``theme_size`` exposed
issuers. In any quarter a theme is shocked with probability ``shock_p``, and the shock is
public that quarter. In the ``shock_lag_q``-th quarter after a shock on a real theme, each
exposed issuer is downgraded with probability ``shock_hazard``, whatever its leverage; a shock
on the third theme does nothing: the decoy. The leverage cause is untouched, so downgrades
rise above 5% a year. The truth is stated once, in ``TRUTH``; it never enters the store.

Observable records (all with ``available_at``):

- financials (``net_leverage`` and ``field_01`` to ``field_10``) for each quarter, available
  45 days after the quarter ends;
- a ``downgrade`` record (value 1) on the day a downgrade happens, available that day; never
  on a quarter's last day, so every quarter-q event is known at q's end and none shares the
  quarter-end timestamp;
- the quarter's ``return`` (carry, minus a fixed loss if downgraded that quarter), available at
  the quarter end;
- an ``event`` record per shock (``issuer`` holds the theme's name), dated 30 days before the
  end of its quarter and available that day;
- an ``exposed_to`` record per issuer of a published theme (value: the theme's index),
  available before the first quarter. Exposures to ``pm_theme`` are not published: the
  scripted PM provides them (``flywheel.pm``);
- a ``spread`` per issuer and quarter, in basis points over the curve of the issuer's peers
  (so it may be negative), available at the quarter end: the market sees the quarter's
  leverage 45 days before the report, so the spread is
  ``spread_per_turn * leverage + noise``. Its 4-quarter change is the cause plus noise, one
  quarter fresher than the financials. The size of its moves is independent of that change and
  is counted as a decoy, though it is weakly related to later downgrades (``caused``);
- a ``text`` per issuer and quarter, available at the quarter end: a templated update of
  ``TOPICS`` sentences, each in a favourable or an unfavourable wording, plus up to
  ``FILLER_MAX`` sentences that say nothing. The number of unfavourable sentences follows the
  same 4-quarter change in leverage with correlation ``tone_corr``; the filler is noise.
  Both come from their own random stream, so every other record is as in a world without them
  (ADR-0040). Both follow leverage whether or not leverage still causes downgrades: where the
  cause is off or stops, they go on moving and stop predicting, as the financial field does.

Reproduce: ``uv run python -m flywheel.world --seeds 20`` prints a JSON summary per seed.
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.special import expit

from .pit import AVAILABLE_AT

FACTOR = "net_leverage"
NOISE_FIELDS = tuple(f"field_{k:02d}" for k in range(1, 11))
FINANCIAL_FIELDS = (FACTOR, *NOISE_FIELDS)
THEMES = ("energy", "rates", "trade")
EVENT, EXPOSED_TO = "event", "exposed_to"  # the two record kinds of the knowledge layer
SPREAD, TEXT = "spread", "text"  # what the Forge reads besides financials (ADR-0040)
FIELDS = (*FINANCIAL_FIELDS, "downgrade", "return", EVENT, EXPOSED_TO, SPREAD, TEXT)
# The templated text: one sentence per topic, in one of two wordings, then filler.
# (topic, favourable wording, unfavourable wording); no word is used on both sides.
TOPICS = (
    ("Leverage", "fell", "rose"),
    ("Liquidity", "improved", "weakened"),
    ("Margins", "widened", "narrowed"),
    ("Covenant headroom", "increased", "shrank"),
    ("Cash flow", "strengthened", "deteriorated"),
    ("Order intake", "grew", "declined"),
    ("Refinancing risk", "eased", "worsened"),
    ("Guidance", "was raised", "was cut"),
)
FILLER = "Management will host a call."
FILLER_MAX = 3
COLUMNS = ("issuer", "field", "period_end", "value", AVAILABLE_AT, "source_id")


@dataclass(frozen=True)
class Truth:
    """The answer key. Parameters are conventions; Design 08 'Why these choices' argues each."""

    a: float = -7.8834  # intercept: 5% annual downgrades when b = 6.0 and step sd = 0.25
    b: float = 6.0  # one sd of the 4-quarter change (0.5) x odds by e^3 ≈ 20 (ADR-0029)
    horizon_q: int = 4  # the cause is the change over 4 quarters
    step_sd: float = 0.25  # quarterly random-walk step, same for the factor and every decoy
    report_lag_days: int = 45  # financials are known 45 days after the quarter ends
    carry_q: float = 0.0125  # quarterly carry (5% a year)
    downgrade_loss: float = 0.08  # fixed loss in the quarter of a downgrade
    # A persistent issuer effect on the hazard's log-odds, unrelated to every field: a null for
    # the referee's issuer test (ADR-0033). 0 = off, and then the world is unchanged.
    issuer_sd: float = 0.0
    # From this quarter index on the leverage cause is gone: the hazard no longer depends on
    # the factor and it alone gives 5% downgrades a year (the event cause, if on, goes on).
    # None = the cause never stops. Every financial value, and which issuers are downgraded
    # in each earlier quarter, are as in the world without it (the day of a downgrade within
    # its quarter may differ).
    stop_q: int | None = None
    # The event cause (ADR-0038). ``shock_hazard = 0`` switches it off, and then every
    # downgrade and every financial value is as in the world without themes.
    themes: tuple[str, ...] = THEMES
    real_themes: tuple[str, ...] = ("energy", "rates")  # "trade" is the decoy theme
    pm_theme: str = "rates"  # its exposures are known to the PM only
    theme_size: int = 10  # issuers exposed to each theme; the rest are exposed to none
    shock_p: float = 0.15  # a theme is shocked in a quarter with this probability
    shock_lag_q: int = 4  # the quarter after a shock in which exposed issuers are hit
    # ... each with this probability. 0.3 until ADR-0041: with 10 issuers a theme, a shock then
    # hit 2 or fewer of them 38% of the time, and a true hypothesis on one theme was approved
    # in 11 of 20 development seeds; at 0.5 it is 5.5% and 17. A rough estimate, set once.
    shock_hazard: float = 0.5
    # What the Forge reads besides financials (ADR-0040). Spread noise 36 bp at 100 bp a turn
    # gives the 4-quarter change of the spread a correlation of 0.7 with the cause; the tone
    # of a text has 0.6 before rounding to whole sentences.
    spread_per_turn: float = 100.0  # bp per turn of net leverage (a convention)
    spread_noise: float = 36.0  # bp, independent per issuer and quarter
    tone_corr: float = 0.6
    factor: str = FACTOR
    noise_fields: tuple[str, ...] = NOISE_FIELDS


TRUTH = Truth()
# Intercept of a hazard with no cause: 1 - (1 - expit(a))^4 = 5% annual downgrades.
NO_CAUSE_A = -math.log(1 / (1 - 0.95**0.25) - 1)


@dataclass(frozen=True)
class World:
    seed: int
    quarter_ends: pd.DatetimeIndex
    records: pd.DataFrame  # observable rows only, in COLUMNS order
    truth: Truth = TRUTH
    # issuer -> theme, every theme, published or not. Not a record: only ``flywheel.pm`` (for
    # ``pm_theme``) and tests read it.
    exposure: dict[str, str] | None = None


def _ids(kind: str, df: pd.DataFrame) -> pd.Series:
    return kind + ":" + df["issuer"] + ":" + df["period_end"].dt.strftime("%Y-%m-%d")


def generate(
    seed: int,
    n_issuers: int = 200,
    n_quarters: int = 40,
    start: str = "2001-03-31",
    truth: Truth = TRUTH,
) -> World:
    """Generate one world. Same seed, same world."""
    if not 0 <= truth.report_lag_days <= 88:  # Q1 has 90 days; a downgrade needs one after it
        raise ValueError(f"report_lag_days must be in [0, 88], got {truth.report_lag_days}")
    rng = np.random.default_rng(seed)
    h = truth.horizon_q
    quarter_ends = pd.date_range(start, periods=n_quarters, freq="QE")
    issuers = np.array([f"I{i:03d}" for i in range(n_issuers)])

    # h + 1 burn-in quarters so the first observed quarter already has a driver: the 4-quarter
    # change to the quarter before it.
    burn = h + 1
    shape = (len(FINANCIAL_FIELDS), n_issuers, n_quarters + burn)
    start_level = rng.normal(3.0, 1.0, size=shape[:2])[..., None]
    walks = start_level + np.cumsum(rng.normal(0.0, truth.step_sd, size=shape), axis=2)
    observed = walks[:, :, burn:]  # (field, issuer, quarter); quarter q is walks index q + burn

    lev = walks[0]
    driver = lev[:, h:-1] - lev[:, : -h - 1]  # (issuer, quarter q): change over 4 quarters to q-1
    # Its own stream, so a world with the effect off is the same world as before.
    effect = (
        np.random.default_rng([seed, 1]).normal(0.0, truth.issuer_sd, size=(n_issuers, 1))
        if truth.issuer_sd > 0
        else 0.0
    )
    logit = truth.a + effect + truth.b * driver
    if truth.stop_q is not None:
        logit[:, truth.stop_q :] = NO_CAUSE_A + effect
    # The event cause, from its own stream so the fields above are those of a world without it.
    r2 = np.random.default_rng([seed, 2])
    k = len(truth.themes)
    if k * truth.theme_size > n_issuers:
        raise ValueError(f"{k} themes of {truth.theme_size} issuers need {k * truth.theme_size}")
    if not 1 <= truth.shock_lag_q < n_quarters:
        raise ValueError(f"shock_lag_q must be in [1, {n_quarters}), got {truth.shock_lag_q}")
    members = r2.permutation(n_issuers)[: k * truth.theme_size].reshape(k, truth.theme_size)
    shocks = r2.random((k, n_quarters)) < truth.shock_p  # (theme, quarter of the shock)
    hit = np.zeros((n_issuers, n_quarters), dtype=bool)
    for j, theme in enumerate(truth.themes):
        if theme in truth.real_themes:
            hit[members[j], truth.shock_lag_q :] = shocks[j, : -truth.shock_lag_q]
    # Either cause may downgrade. One uniform draw per issuer and quarter, so every downgrade
    # of the world without themes happens here too, in the same issuer and quarter (the day
    # within the quarter is drawn after all downgrades, so it may differ).
    downgraded = rng.random(driver.shape) < 1 - (1 - expit(logit)) * (1 - truth.shock_hazard * hit)

    q_idx = np.arange(n_quarters)
    fin = pd.DataFrame(
        {
            "issuer": np.tile(np.repeat(issuers, n_quarters), len(FINANCIAL_FIELDS)),
            "field": np.repeat(FINANCIAL_FIELDS, n_issuers * n_quarters),
            "period_end": np.tile(quarter_ends[np.tile(q_idx, n_issuers)], len(FINANCIAL_FIELDS)),
            "value": observed.reshape(-1),
        }
    )
    fin[AVAILABLE_AT] = fin["period_end"] + pd.Timedelta(days=truth.report_lag_days)
    fin["source_id"] = _ids("fin", fin) + ":" + fin["field"]

    # A quarter-q downgrade falls strictly after quarter q-1's report and strictly before q ends.
    ii, qq = np.nonzero(downgraded)
    first = quarter_ends - pd.offsets.QuarterEnd() + pd.Timedelta(days=truth.report_lag_days + 1)
    last = quarter_ends - pd.Timedelta(days=1)
    span_days = (last - first).days.to_numpy()[qq] + 1
    dates = first[qq] + pd.to_timedelta(rng.integers(0, span_days), unit="D")
    dg = pd.DataFrame(
        {"issuer": issuers[ii], "field": "downgrade", "period_end": dates, "value": 1.0}
    )
    dg[AVAILABLE_AT] = dg["period_end"]
    dg["source_id"] = _ids("rtg", dg)

    ret = pd.DataFrame(
        {
            "issuer": np.repeat(issuers, n_quarters),
            "field": "return",
            "period_end": quarter_ends[np.tile(q_idx, n_issuers)],
            "value": (truth.carry_q - truth.downgrade_loss * downgraded).reshape(-1),
        }
    )
    ret[AVAILABLE_AT] = ret["period_end"]
    ret["source_id"] = _ids("ret", ret)

    jj, sq = np.nonzero(shocks)
    ev = pd.DataFrame(
        {
            "issuer": np.array(truth.themes)[jj],
            "field": EVENT,
            "period_end": quarter_ends[sq] - pd.Timedelta(days=30),
            "value": 1.0,
        }
    )
    ev[AVAILABLE_AT] = ev["period_end"]
    ev["source_id"] = _ids(EVENT, ev)
    public = [j for j, th in enumerate(truth.themes) if th != truth.pm_theme]
    before = quarter_ends[0] - pd.offsets.QuarterEnd(1)  # known before the first quarter
    ex = pd.DataFrame(
        {
            "issuer": issuers[members[public].reshape(-1)],
            "field": EXPOSED_TO,
            "period_end": before,
            "value": np.repeat(np.array(public, dtype=float), truth.theme_size),
            AVAILABLE_AT: before,
        }
    )
    ex["source_id"] = (
        "link:" + ex["issuer"] + ":" + np.repeat(np.array(truth.themes)[public], truth.theme_size)
    )

    sp, tx = _market(seed, truth, issuers, quarter_ends, lev[:, burn:], lev[:, burn - h : -h])
    records = (
        pd.concat([fin, dg, ret, ev, ex, sp, tx], ignore_index=True)
        .sort_values([AVAILABLE_AT, "issuer", "field"], kind="stable")
        .reset_index(drop=True)[list(COLUMNS)]
    )
    exposure = {issuers[i]: th for j, th in enumerate(truth.themes) for i in members[j]}
    return World(seed, quarter_ends, records, truth, exposure)


def caused(field: str, transform: str) -> bool:
    """The answer key for a recipe: whether its feature follows the leverage cause. The spread
    follows leverage, so its change and its one-quarter momentum do. A text's length and
    every transform of a decoy field do not. The volatility of the spread's moves is counted
    as a decoy too: it is independent of the 4-quarter change to the decision date, but a
    large last move makes the next quarters' changes large, and the hazard is convex, so its
    correlation with the label is about 0.01 against 0.19 for the spread's change (ADR-0040).
    Counting it as a decoy is the strict side: an approval of it would count against the run."""
    return field == FACTOR or (field, transform) in {
        (SPREAD, "change"), (SPREAD, "momentum"), (TEXT, "tone")
    }  # fmt: skip


def _market(
    seed: int,
    truth: Truth,
    issuers: np.ndarray,
    quarter_ends: pd.DatetimeIndex,
    lev: np.ndarray,
    lev_back: np.ndarray,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The spread and the text of each issuer and quarter, both public at the quarter end.
    ``lev`` is the leverage of quarter q, ``lev_back`` that of 4 quarters before: their
    difference drives the hazard of quarter q + 1."""
    r3 = np.random.default_rng([seed, 3])  # its own stream: the rest of the world is unchanged
    n_issuers, n_quarters = lev.shape
    who = np.repeat(issuers, n_quarters)
    when = quarter_ends[np.tile(np.arange(n_quarters), n_issuers)]
    spread = truth.spread_per_turn * lev + r3.normal(0.0, truth.spread_noise, size=lev.shape)
    sp = pd.DataFrame({"issuer": who, "field": SPREAD, "period_end": when,
                       "value": spread.reshape(-1), AVAILABLE_AT: when})  # fmt: skip
    sp["source_id"] = _ids("spr", sp)

    k = len(TOPICS)
    cause = (lev - lev_back) / (truth.step_sd * math.sqrt(truth.horizon_q))  # unit variance
    c = truth.tone_corr
    z = c * cause + math.sqrt(1 - c * c) * r3.normal(size=lev.shape)
    bad = np.clip(np.rint(k / 2 + z * k / 4), 0, k).astype(int)  # unfavourable sentences
    order = r3.random((*lev.shape, k)).argsort(axis=2)  # which topics are the unfavourable ones
    filler = r3.integers(0, FILLER_MAX + 1, size=lev.shape)
    days = quarter_ends.strftime("%Y-%m-%d")
    texts = []
    for i in range(n_issuers):
        for q in range(n_quarters):
            body = " ".join(
                f"{topic} {no if order[i, q, j] < bad[i, q] else yes}."
                for j, (topic, yes, no) in enumerate(TOPICS)
            )
            tail = (" " + FILLER) * int(filler[i, q])
            texts.append(f"{issuers[i]} quarterly update, {days[q]}. {body}{tail}")
    tx = pd.DataFrame({"issuer": who, "field": TEXT, "period_end": when,
                       "value": pd.Series(texts, dtype=object), AVAILABLE_AT: when})  # fmt: skip
    tx["source_id"] = _ids("txt", tx)
    return sp, tx


def summary(world: World) -> dict:
    """Counts a reader can check against the stated truth (5% annual downgrades from the
    leverage cause, about 8% with the event cause on)."""
    r = world.records
    n_issuers = r.loc[r["field"] == "return", "issuer"].nunique()
    n_quarters = len(world.quarter_ends)
    n_dg = int((r["field"] == "downgrade").sum())
    return {
        "seed": world.seed,
        "issuers": n_issuers,
        "quarters": n_quarters,
        "records": len(r),
        "downgrades": n_dg,
        "shocks": int((r["field"] == EVENT).sum()),
        "annual_downgrade_rate": round(n_dg / (n_issuers * n_quarters) * 4, 4),
    }


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--seeds", type=int, default=1)
    args = p.parse_args()
    print(json.dumps([summary(generate(s)) for s in range(args.seeds)], indent=1))


if __name__ == "__main__":
    main()
