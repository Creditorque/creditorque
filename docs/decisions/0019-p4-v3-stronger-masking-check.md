# 0019 — p4 thesis v3: stronger-masking check of the direction labels (pre-registered)

Status: accepted    Date: 20261120T1202

## Context
Thesis v3 (ADR-0018) met E1–E4: the event issuer has 1 relevant alert, 712 days before the
event, the control none, 6 of 28 other issuers alert (`reports/p4/replay_v3/`, design 05 §7.4).
ADR-0018 counts that as "separates, pending a look-ahead check". The model that labels an
amendment `distress` may know which issuer later failed. The masked excerpts still name lenders,
counterparties and subsidiaries, and ADR-0016's probe named both issuers from masked sections.
The event issuer's pass rests on one amendment retold in 5 filings and labelled distress 2,
unclear 2, routine 1.

**What is already known.** The ADR-0018 labels and excerpts, including the event issuer's, were
read in the v3 review. No probe has run on any excerpt, and no label exists for any excerpt
masked by the rule below. The rule and its ladder were checked only mechanically: every excerpt
builds, and no rare capitalised word is left. That check counted names but ran no probe and no
label.

## Options
1. Accept v3 as it stands. The look-ahead risk ADR-0018 named stays untested.
2. Mask more of the event issuer's 13 excerpts only and relabel them (13 calls plus probes).
   Cheap, but if masking itself makes text harder to read, the event issuer's labels fall for a
   reason that has nothing to do with memory, and there is nothing to compare against.
3. **Mask all 98 excerpts more strongly and relabel them all, after a probe shows the event
   issuer's excerpts can no longer be attributed to it.** Rerun the replay on the new labels.
   Every issuer is treated alike, so a fall in `distress` labels at the peers too shows the
   masking, not memory.
4. Paraphrase each excerpt with an LLM to strip names. A paraphrase written by the model that
   may remember the issuer can carry that memory into the text.

## Decision
Option 3.

- **Masking** (`p4_knowledge_layer/strongmask.py`), applied to ADR-0018's masked excerpt:
  - **Rare capitalised words.** Any token with a capital letter is replaced by `Name1`,
    `Name2`, … in order of appearance, unless it appears in the window filings of at least 10
    of the 30 issuers.
    - The first-principles basis: a word identifies an issuer only if few issuers use it.
    - 10, a third of the issuers, is a convention.
    - The rule names no organisation and needs no list of what identifies whom. A lender used
      by many issuers stays, because it does not single one out.
  - **Contacts.** E-mail addresses, web addresses and phone numbers become `[contact]`.
  - **Unchanged.** Ratios, percentages and the year shift stay, because the direction is read
    from them.
- **Ladder, fixed now.** If the probe still names the issuer at one level, the next level adds:
  - Level 1: rare capitalised words and contacts.
  - Level 2: also currency amounts, which become `[amount]`.
  - Level 3: also the month and day of dates, which become `[month]`.

  The step stops at the first level where the probe names the event issuer in none of its 13
  excerpts. Only probe results choose the level. No label is made before the level is fixed.
- **Probe.** ADR-0016's identification prompt (version 1), once per excerpt. "Named" means the
  guess contains a word of the issuer's EDGAR names. The same probe also runs on the 13
  ADR-0018 excerpts as a positive control: it shows whether the probe can name the issuer from
  an excerpt at all.
- **Labels.** All 98 amendments are labelled on their excerpts at the chosen level, with the
  same direction prompt (version 1, unchanged; one thing changes at a time). The new labels are
  written to a separate file, and ADR-0018's labels stay.
- **Replay.** `standard_v3` unchanged, on the new labels. The inputs hash covers them.
- **Ledger.** Trial `p4-replay-standard-v3-strongmask`, family `p4_replay`, its fifth trial.
  If no level passes the probe, the step records the trial as abandoned ("not testable") so
  the trial is still counted.
- **Steps.** `--step strongmask_probe` (13 to 52 calls), `--step strong_direction` (98 calls),
  `--step replay_v3_strong` (no call). Report: `reports/p4/replay_v3_strong/`.

**Expectations (written before any probe or label of this trial):**
- S1: at some level of the ladder the probe names the event issuer in none of its 13 excerpts.
- E1–E4 of ADR-0015, restated word for word, on the new labels:
  - E1: the event issuer has at least one relevant alert, the first at least 90 days before
    the event.
  - E2: the control issuer has fewer relevant alerts than the event issuer.
  - E3: fewer than half (at most 13) of the other 28 issuers have any relevant alert.
  - E4: contradictions are common (at least one issuer in three has one), because extraction
    errors and different definitions (cash with or without restricted cash) both produce them.
- Reported beside the verdict, not part of it:
  - the positive-control probe count;
  - the event issuer's labels, new against ADR-0018's;
  - the peers' `distress` count, new against ADR-0018's;
  - the sensitivity with `unclear` counted as distress.

**How the outcome is read (fixed now):**
- **S1 fails.** Not testable. v3 stays "separates, pending a look-ahead check" and is not
  claimed further, and p4's thesis work stops at v3.
- **S1 holds and E1–E3 hold.** v3's separation of this event does not depend on the model
  recognising the event issuer, as far as the probe can tell. It is still one event and one
  amendment, so it is no evidence of a general signal.
- **S1 holds and E1 fails:**
  - If the peers' `distress` labels also fall to at most 1 (from 3), the masking removed text
    the labels need, and the result is inconclusive.
  - Otherwise ADR-0018's event label depended on what the stronger masking removed, and v3's
    pass is withdrawn.
- **S1 holds, E1 holds and E2 or E3 fails.** v3 is not confirmed.

## Consequences
- The probe's limits:
  - it asks the model to name the company, and a model may use partial recognition (sector,
    era) without naming it;
  - "named none" is the operational test, not proof of no memory;
  - if the positive control also names none, the probe cannot attribute even ADR-0018's
    excerpts, and S1 is weak evidence; that count is reported.
- Calls: 111 to 150 in total, because no new excerpt matches a cached prompt.
- Wrong if: the strong excerpts make most labels `unclear` (over half). Then the masking
  destroyed the text the label needs and the trial does not test memory. The `unclear` count
  is reported.
