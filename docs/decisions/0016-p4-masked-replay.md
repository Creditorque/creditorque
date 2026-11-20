# 0016 — p4 masked replay: masking rule and expectations (pre-registered)

Status: accepted    Date: 20261120T1017

## Context
The LLM that extracts facts may know how the event issuer's story ended (CLAUDE.md, LLM usage:
when text features feed an evaluation, also run the masked variant; Design 05 §7). The unmasked
replay (ADR-0015, trial `p4-replay-standard-unmasked`) gave the event issuer 4 relevant alerts,
all covenant amendments, and the control none. If those alerts came from the model's memory of
the outcome rather than from the text, they would vanish when the model cannot tell which issuer
or which years it is reading.

## Options
1. Mask all 30 issuers and rerun the whole replay. Retests E3 and E4 too; about 650 calls.
2. Mask only the event and control issuers (39 calls). Tests whether their alerts depend on
   identity; the 28 peers keep their unmasked facts, so the base rate is not retested.
3. Mask names only, keep dates. Cheaper to build, but the dates alone (a telecom issuer with
   covenant amendments in 2018–2019) may let the model recall the issuer.

## Decision
Option 2, with names, tickers, subsidiary abbreviations and years masked (`mask.py`):
- **Names:** distinctive words of the issuer's current and former EDGAR names, whole words in
  Title or UPPER case; generic words (Inc., Communications, Holdings, …) stay.
- **Tickers:** EDGAR's current tickers plus symbols on the cover page's exchange row or after
  "NYSE:" / "Nasdaq:".
- **Abbreviations:** quoted defined terms of 2–6 capitals, defined within 150 characters after a
  masked name and starting with a name word's initial (a subsidiary's short name). Other defined
  terms ("Amendment", counterparties) stay.
- **Years:** every year 1950–2079 not inside a larger number shifted +12 (into years the model
  has no record of; a multiple of 4 keeps 29 February valid), in the text and in the prompt's
  period and filing dates. Extracted dates and maturity years are shifted back before storage.
- A masked document that still contains a masked word fails the run (`Masker.residual`).
- **Identification probe:** one call per issuer on its longest masked section asks which company
  and which year it is. Only whether the guess contains a masked name word is reported.
- Same template (v3), thesis, alert rules, checkpoints and point-in-time assertions as the
  unmasked replay. Logged as trial `p4-replay-standard-masked`, family `p4_replay` (trial 2).

**Expectations, written before the masked run** (reported whatever the outcome):
- M1: the event issuer still has a relevant alert at least 90 days before the event.
- M2: the control still has fewer relevant alerts than the event issuer.
- M3: the event issuer keeps at least half of its unmasked relevant alerts (at least 2 of 4).
- M4: the probe names neither issuer.
- Prediction: M1–M3 pass, because each of the 4 alerts is an amendment stated with its date in
  the filing text. M4 is uncertain: people's names, the address, products and acquisitions stay
  in the text.

## Consequences
- Wrong if: M1 or M3 fails while M4 passes; then the unmasked alerts depended on the model
  knowing the issuer, not on the text.
- If M4 fails, a pass of M1–M3 is not evidence against memory: the model still knew the issuer.
- The masking is partial by design (names of people, places, counterparties and products stay);
  it lowers the model's ability to recall the outcome, it does not remove it.
- E3 failed unmasked (ADR-0015) and is not retested here; this trial cannot rescue the replay's
  verdict, only show whether the event issuer's alerts are text-borne.
