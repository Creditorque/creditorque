# 0038 — The PM's skills are tested by the same referee; the event cause sits on top of the leverage cause

Status: accepted    Date: 20261122T1647

## Context
Step 2 of ADR-0037 adds a scripted PM, a knowledge layer (issuers, macro themes, market
events) and skills that fire insights, with two conditions fixed in advance: the PM's true
skill is approved in at least 13 of 20 seeds and the skill on the decoy theme in at most 2;
no insight reads ahead. ADR-0037 also said downgrades stay at 5% a year and that shocks on two
themes raise downgrades "for a year".

Before any acceptance run, a simulation on development seeds 100-119 (quarterly, outside the
package) showed that this design cannot meet its bar. Each row is one formulation, 20 seeds:

| World | How a skill was scored | True skill approved | Decoy skill approved |
|---|---|---|---|
| Effect multiplies the leverage odds, total kept at 5%; every issuer in a theme | A 0/1 feature on all issuers, against the rate of all issuers | 0 to 2 | up to 9 |
| Same | On the theme's issuers only | 2 to 6 | 0 to 1 |
| Same | Only on rows where it fired | 0 to 2 | 0 to 1 |
| Effect on top of the leverage cause, for four quarters; every issuer in a theme | Fired rows, against the same issuers when it did not fire | 5 to 7 | 1 to 2 |
| Same, 10 issuers a theme | Same | 4 to 11 | 0 to 1 |
| Effect on top, in the fourth quarter after the shock only; 10 issuers a theme; one skill names both real themes | Same | 19 | 1 |

What is fundamentally true:
- Evidence for a rate difference grows with n x (difference)^2, and this world holds about ten
  downgrades a year. A second cause strong enough to test takes them from the first if the
  total is fixed, and the same number of extra downgrades is worth more evidence in few
  issuers hit hard than in many hit lightly.
- A label is a year long. If the effect is spread over the year after a shock, the days just
  before the shock and the last days of the skill's window see part of it: fired and not fired
  blur into each other, and a block of dates at the edge is as likely to count against the
  skill as for it.
- Being in a theme is itself information when a theme's issuers are downgraded more often. A
  test against the rate of all issuers then passes a rule on the decoy theme for saying, in
  effect, "these issuers are safer". A skill must be compared with the same issuers when it
  did not fire.

## Options
1. **Keep the design and lower the bar** until the diffuse effect passes.
2. **A larger world** (more issuers), so both causes have events to spare; every earlier
   number changes and the run takes three times as long.
3. **Put the event cause on top of the leverage cause, concentrated and at a fixed lag**, and
   judge a skill only where it speaks.

## Decision
Option 3. Parameters were set on development seeds 100-119 and the bars were fixed before
seeds 0-19 were run. They were run twice, and both runs are reported: a review of the first
run found that the judge could pass a skill for being reliably wrong about the direction (see
"How a skill is judged"); the forecast was corrected, the views were moved inside the run, and
the run was repeated. Every count in the verdict is the same in both.

**Mock World.** Three macro themes (energy, rates, trade), 10 issuers exposed to each, the
other 170 to none. Each quarter a theme is shocked with probability 0.15; the shock is public
30 days before the quarter ends. In the fourth quarter after a shock on energy or rates, each
exposed issuer is downgraded with probability 0.3, independently of its leverage; a shock on
trade does nothing. The leverage cause is unchanged, and each downgrade of the world without
themes still happens, in the same issuer and quarter. Downgrades are therefore about 6.9% a year, not 5%: this replaces that
sentence of ADR-0037. The world with no cause has neither effect; in the world whose cause
stops, leverage stops and the shocks go on. Exposures to energy and trade are published;
exposures to rates are known only to the PM.

**Scripted PM** (`flywheel/pm.py`). Three skills, stated before the first quarter: after a
shock on energy or rates, review exposed issuers for a year (true); the same for trade
(decoy); the first, narrowed to issuers whose leverage is rising. Ten links: the rates
exposures. Three views at quarter 72 (four turns into the run), on figures public that day: the two issuers whose
leverage rose most and the one whose first decoy field rose most.

**Knowledge Engine.** `digest` turns each note into a skill, a link or a view that keeps its
note as source. `layer` holds the published links, the PM's links and the events known at
t; `reach(event, t)` returns the issuers an event reaches with the path (event, link).
`insights` fires every skill at t: one insight per issuer, with its path.

**How a skill is judged** (Studio, family `<family>.skills`, one trial per skill). Rows:
every decision date with a closed label, every issuer linked that day to one of the skill's
themes; a row fired or did not. Walk-forward as for a spec. Where the skill fired the forecast
is the downgrade rate measured, in the training fold, where it fired; the reference is the
rate of the same issuers where it did not. A row that did not fire is no evidence: forecast
and reference are equal. A skill claims that firing raises the rate, so a fold whose training
rows say it lowers it makes no forecast either. The same judge decides (sign-flip over blocks,
issuer-clustered test, Benjamini-Hochberg over the three skills). A skill is approved if the
judge passes it and its firing raises the measured rate.

The skills are a family of their own, apart from the 22 specs. With three trials
Benjamini-Hochberg cannot bind (an adjusted p is at most 0.075, below the 0.10 it is compared
with), so a skill's bar is p at most 0.025 where a spec among 22 can need 0.0045. ADR-0037
said one family would grow; this is a departure from it. Judged as one family of 25 from the
saved ledgers, the true skill would be approved in 16 of 20 seeds and the narrowed one in 6.

**Trading and the record.** An approved skill's insight reaches Systematic Credit as a score:
the rate measured where the skill fired, on every row resolved by t. Systematic Credit is
unchanged. Outcomes resolves the score like any other, so the skill has a live record and the
Studio withdraws it by the rule of ADR-0036. Outcomes also grades every insight of every skill
and every view a year later; a view is never traded.

**Conditions 8 and 9**, added to the seven: the true skill approved in at least 13 of 20 seeds
and the decoy skill in at most 2; at least one insight fired and no record on any insight's
path published after the insight's day, checked against the world's own dates.

| | Development seeds 100-119 | Acceptance seeds 0-19, both runs |
|---|---|---|
| True skill approved | 18 | 18 |
| Decoy skill approved | 0 | 0 |
| A skill approved in the world with no cause | 0 | 0 |
| Insights fired, records on a path published late | 15,724, 0 | 16,342, 0 |
| Factor passed; decoy specs passed | 20; 0 | 18; 0 |
| No-cause seeds with a spec passed | 0 | 0 |
| Active return after costs above zero | 20 | 19 |
| Factor suspended; where the cause stops | 0; 20 | 0; 18 |

Reproduce: `uv run python -m flywheel.run --seeds 20 --first-seed 100 --accept` (development)
and without `--first-seed` (acceptance), about 3 minutes each. The simulation behind the table
in Context was a scratch script that changed with each formulation and was not kept.

**What the review measured** (a read-only review of the first run; its scripts were not kept
in the repository). On 400 fresh worlds (seeds 300-699) with 10,400 skills that have no
effect, the judge alone passed 2.4% to 3.3% at a nominal 2.5%, almost all of them skills whose
firing lowered the rate, and the approval rule passed 0.16% to 0.25%. That is why the
direction now sits inside the forecast; a test in `tests/flywheel/test_knowledge.py` checks,
on made-up histories, that a skill with no effect is rarely passed and that one whose firing
lowers the rate never is. Development seeds 100-119 were run again after the correction, with
the same counts.

## Consequences
- The active-return condition can now be met by the skill alone: seed 0 found no factor and
  earned 2.33% of NAV from 200 decisions on insights, and where the leverage cause stops the
  book still ends above zero in 18 of 20 seeds. The run does not split the return by source
  (step 5 does), so nothing here shows what the leverage signal earns in this world.
- The Forge's leverage scores are biased upward: its one fit sees the event downgrades as
  unexplained. On seeds 300-303 the mean fitted probability of an issuer outside the real
  themes rose from about 0.047 to about 0.064, and the share of scores above the entry level
  from 6-9% to 12-16%. This, more than the shocks themselves, is the likely reason the book
  trades more (not isolated).
- Seeds 0-19 are new worlds for conditions 8 and 9 only. Every financial value and every
  leverage downgrade is that of the earlier world, on which conditions 1 to 7 had been run
  before.
- The event cause is artificial in one respect on purpose: the lag is exactly four quarters,
  so every day the skill fires sees the whole effect and no other day sees any of it.
- A skill has scores only on the dates it fired, so a block of its live record is four fired
  dates, not one label horizon, and each block rests on about ten issuers: the withdrawal rule
  is noisier for a skill than for a signal, and the 3 of ADR-0036 was set for the factor,
  not for skills. In the acceptance run it withdrew the true skill in 1 of the 18 seeds that
  approved it and the narrowed skill in 3 of 10. No condition bounds this.
- The narrowed skill is compared with the same issuers when it did not fire, which includes
  shocked issuers whose leverage was not rising: it passes by inheriting the shock. Whether
  narrowing helps is not tested.
- The report's block count (14) includes blocks in which a skill never fired; the evidence is
  in the others.
- A skill's evidence rests on 20 issuers. A skill naming one theme passed in 11 to 15 of 20
  development seeds: with fewer shocks, fewer blocks carry evidence.
- Systematic Credit's assumed base rate stays 0.05: it is still the rate of an issuer no
  shock reaches, though not of the scores compared with it (above). The book trades far more
  (median 3,978 decisions a seed). Costs take 16% of the gross.
- `invest` did not change, so its version does not move (ADR-0037's table said it would).
- The factor is no longer found in seed 0, the market the site showed (the extra downgrades
  are noise to the leverage fit); the site shows the first market in which it is found.
- Views: 10 of 60 were followed by a downgrade. They are recorded and graded; nothing reads
  the grade yet.
- The acceptance run takes about 3 minutes on 8 cores (was 90 seconds).

## Revisit if
Shocks coincide with market-wide stress (a comparison with the same issuers on other days has
no control for time); a skill must be tested on a world where the lag is not known; one theme alone should carry a
skill; the PM's links are wrong as well as right; views should feed a hypothesis.
