# 0040 — The Signal Forge reads a spread series and a quarterly text

Status: accepted    Date: 20261122T1915

## Context
Step 3 of ADR-0037 (system v1.8.0 after ADR-0039): the Forge made recipes on financial fields
only. The design asks for three families: bond time series (spread change, momentum,
volatility), text (a tone from a scripted reader, also run with names and dates masked) and
financial fields. Its condition, fixed in ADR-0037: the spread recipe and the tone recipe are
each approved in at least 13 of 20 seeds, and decoys are at most 10% of approvals. Its named
risk: a spread built from the true hazard would make every other input pointless.

What is fundamentally true:
- A market price and a company's own words are public before its financial statements. That
  timing is the reason to read them. A mock of them should differ from the financial field in
  when it is known and how noisy it is, and in nothing else.
- The world's leverage cause is the change in net leverage over 4 quarters. A decision at
  quarter end t is labelled by the next 4 quarters, whose hazards are driven by the changes to
  t, t+1, t+2 and t+3. The financial recipe knows the change to t-1 (the report of t arrives 45
  days later): it shares 3, 2, 1 and 0 of the 4 quarterly steps with those four drivers, 1.5
  drivers' worth. A series public at t that carries the change to t shares 4, 3, 2 and 1: 2.5
  drivers' worth, times its correlation with that change.
- A decoy should be unrelated to the cause by construction, not by hope, and where it is not
  exactly so the record should say by how much. For jointly Gaussian moves, each of which has
  the same covariance with their sum, the moves less their mean are independent of the sum:
  the size of the spread's moves says nothing about the change they add up to. It does say a
  little about what follows (below).
- A reader that counts words from a fixed list cannot recognise a company or a date. Masking
  matters for a reader that can (a language model); for this one it can only be an invariant.

## Options
For the spread:
1. **The true hazard plus noise**, as the design row said. It would also carry the event
   cause, including the theme whose exposures only the PM knows, and make the PM's skill a
   copy of a price.
2. **Leverage as the market sees it**: `spread = 100 bp x net leverage of the quarter +
   noise`, public at the quarter end. Its 4-quarter change is the cause plus noise, one
   quarter fresher than the report. It says nothing about shocks.

For the masked variant:
1. **A second traded recipe** on the masked text. With a word-count reader it equals the
   first, so the family would hold the same trial twice and two sources would share every
   position.
2. **An invariant, checked on every text of every run**: the tone of the masked text equals
   the tone of the text. It becomes a comparison of two forecasts on the day a reader that
   can recognise names is plugged in.

## Decision
Option 2 in both.

**World** (`flywheel/world.py`, own random stream, so every other record of a seed is as in
v1.7.0):
- `spread`: per issuer and quarter, in basis points over the curve of the issuer's peers (it
  may be negative), available at the quarter end. `100 x leverage + N(0, 36 bp)`. The noise
  gives its 4-quarter change a correlation of 0.70 with the cause: 2.5 x 0.7 = 1.75 drivers'
  worth against the report's 1.5. A count of shared steps, which treats the hazard as linear:
  a heuristic, set once and not searched.
- `text`: per issuer and quarter, available at the quarter end. Eight topic sentences, each in
  a favourable or an unfavourable wording, then 0 to 3 filler sentences. The number of
  unfavourable sentences is `round(4 + 2z)` clipped to 0..8, where z has correlation 0.6 with
  the same 4-quarter change (1.5 drivers' worth, as the report); after rounding the measured
  correlation of the tone is 0.59. The filler is independent of everything.

**Kernel**: two transforms for a series: `momentum` (the move over one quarter) and
`volatility` (the standard deviation of the last 4 quarterly moves). A row needs every quarter
it reads to be present and public.

**Forge** (`flywheel/signals.py`): 27 recipes: 11 financial fields x (level, change), the
spread x (change, momentum, volatility), the text x (tone, length). `tone` = (unfavourable -
favourable words) / (both); `length` = number of words. `mask` replaces issuer names and
dates. A text recipe reads each text into a number and takes the latest one known.

**The answer key** (`world.caused`): the spread's change and momentum and the text's tone
follow the cause, with every transform of net leverage. Decoys: the 20 recipes on decoy
fields, the spread's volatility, the text's length (22 of 27). The text's length depends only
on the filler and is an exact decoy. Volatility is not exact. The 4 moves are d_j = 100 s_j +
e_j - e_j-1, and each has the same covariance with the sum of the steps s, so the moves less
their mean, and with them the sample variance, are independent of the 4-quarter change to
the decision date (measured on 129,600 rows of development seeds: correlation with that
change 0.009, with its square -0.005; length 0.004 and -0.007). But the label covers the next
four quarters, whose changes still contain the last one, two or three of those steps, and
the hazard is convex: a window with one large late move has both a higher volatility and a
higher chance of a downgrade. A review measured it on 4 million simulated rows: correlation
of volatility with the square of the last step 0.07, with the realized label 0.008 (the
spread's change: 0.19); downgrades within a year rise from 4.16% in the lowest fifth of
volatility to 4.61% in the highest. Volatility is counted as a decoy all the same, which is
the strict side: an approval of it would count against the run. It was approved in no seed.

**Condition 12**, fixed before the run: the spread-change recipe and the tone recipe are each
approved in at least 13 of 20 seeds, at least one text was read, and no text of any seed
changes its tone when masked. The "decoys at most 10% of approvals" half of the design's
condition is condition 2, which now counts the two new decoys.

Nothing was tuned. Six development seeds (100-105) at these settings, then 20. Both runs'
outputs are kept, untracked like every run: `data/flywheel/runs/20261122T2359_v180_dev100`
and `data/flywheel/runs/20261123T000512_v180`. That the settings were not changed between
them is this record's statement; the repository cannot show it.

| | Development seeds 100-119 | Acceptance seeds 0-19, run once |
|---|---|---|
| Spread-change recipe approved | 20 | 19 |
| Tone recipe approved | 20 | 20 |
| Texts read, largest change of tone under masking | 448,000, 0 | 448,000, 0 |
| Leverage-change recipe approved | 20 | 19 (seed 1 misses it; v1.7.0 missed it in seeds 0 and 1) |
| Spread momentum approved (follows the cause weakly; in no condition) | 20 | 19 |
| Decoys among approvals (22 of the 27 recipes are decoys) | 0 of 80 | 0 of 77 |
| No-cause world: seeds with an approval | 0 | 0 |
| Active return after costs above zero | 20 | 20 |
| The other conditions | hold | hold: true skill 18, decoy skill 0, 16,342 insights none late, factor's account above zero in 19, largest gap 4.1e-16, factor withdrawn in 0 and in 18 where the cause stops, traces 69,745 / 69,745 |

Accounts over seeds 0-19, as a share of NAV summed over the 20 seeds:

| Source | Seeds with an account | Above zero after costs | Median after costs | Before costs | Costs |
|---|---|---|---|---|---|
| Spread change | 19 | 19 | 0.57% | 0.136 | 0.029 |
| Text tone | 20 | 20 | 0.48% | 0.131 | 0.031 |
| Leverage change | 19 | 19 | 0.38% | 0.085 | 0.017 |
| Spread momentum | 19 | 19 | 0.09% | 0.020 | 0.005 |
| The PM's true skill | 18 | 18 | 0.71% | 0.159 | 0.005 |
| The narrowed skill | 10 | 10 | 0.18% | 0.023 | 0.001 |

**What two more inputs bought.** Approval, and no money where a signal on the cause was
already approved. The book's return before costs over the 20 seeds is 0.554 against 0.527 in
v1.7.0, its costs 0.088 against 0.080, the median after costs 2.35% against 2.34%. All of the
difference is two seeds. In the 18 seeds where the leverage recipe is approved in both
versions, the return before costs is 0.502 in both and costs are 0.079 in both. In seeds 0
and 1 v1.7.0 approved no recipe, and now one on the same cause is: seed 0 earns 0.035
against 0.025 (its skill alone), seed 1 0.016 against nothing. After costs the book is lower
than in v1.7.0 in 6 of the 20 seeds. The accounts moved: the recipes together hold 0.371
before costs where the leverage recipe held 0.290; the leverage recipe's own account is
0.085; the true skill's fell from 0.206 to 0.159 and the narrowed skill's from 0.031 to
0.023. A likely reason, not tested: the recipes now open, a quarter earlier or together,
names that the leverage recipe or a skill opened before. The mean realized Brier score over
the seeds that approved each recipe is 0.0528 (spread change), 0.0530 (leverage change),
0.0541 (momentum) and 0.0543 (tone); the sets of seeds differ, so this is not a ranking.
Where the cause stops, four signals have to be withdrawn instead of one: the median after
costs is 0.79% against 1.00%, with a median of 2,744 decisions a seed against 1,272. There
the leverage recipe is withdrawn in all 18 seeds that approved it, the spread change in all
19, the tone in all 20 and momentum in 18 of 19; turn 16 is the earliest the rule allows, and
15, 16, 19 and 14 of them are withdrawn at it. In the world whose cause holds, the tone recipe is withdrawn in 1 seed of 20 (turn 16)
and momentum in 1 (turn 36); condition 6 counts the leverage recipe only.

Versions: Mock World 0.6.0, kernel 0.5.0, Signal Forge 0.6.0, system 1.8.0.

Reproduce: `uv run python -m flywheel.run --seeds 20 --first-seed 100 --accept` (development)
and `uv run python -m flywheel.run --seeds 20 --accept` (about 5 minutes each on 8 cores; 3
minutes before this step: 27 recipes and two more records per issuer and quarter).

## Consequences
- The Forge has three families and one way to make any of them: a number per issuer and
  date from records public by then, a logistic fit, a probability with its reference. The
  Studio, Systematic Credit and Outcomes did not change.
- The spread recipe does not stop the tone recipe from being approved, and the tone's
  positions pay for themselves in all 20 seeds with the spread in the same book. As a source
  of return they are the same bet: where one signal on the cause was already approved, three
  more added nothing before costs.
- Limits. Every new input reads the leverage cause; none reads the event cause, which a real
  spread would price. Systematic Credit takes the largest edge across approved sources: the
  largest of four noisy edges is above the entry more often than one, and nothing combines
  the signals into one probability. The masked check cannot fail for a word-count reader; no
  language-model reader is built, and the texts are templates, exact for the word list. The
  spread has no market-wide move, no liquidity and no floor. The `claude -p` Idea agent still
  chooses from financial fields only. The Knowledge Engine's `Context` still lists financial
  facts only: a score's `fact_ids` name the spread or text records it used, the Context does
  not carry them. Withdrawals of a recipe other than the leverage one are reported and are
  in no condition. The family is 27 recipes of which 5 follow the cause. More true recipes
  make the Benjamini-Hochberg step more lenient for each of them: the leverage recipe is
  approved in seed 0, where v1.7.0 turned it down, so its approval now depends in part on
  redundant recipes being in the family. Condition 2 is looser for the same reason: decoys
  are a share of all approvals, and with 77 approvals on one cause about 8 decoy approvals
  would still be under 10%, against 2 with the 18 approvals of v1.7.0 (there were none).
  The store's `value` column now holds numbers and texts.
- Revisit if a reader that can recognise a company or a date replaces the word list (the
  masked variant then becomes a second forecast to compare, per text); if signals are to add
  to each other (a combined probability, or a second cause for the new inputs to read); if
  the spread should price shocks.
