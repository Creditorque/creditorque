# 0043 — The loop is a core and four rings; the core runs by default

Status: accepted    Date: 20261126T2138

## Context
System v1.10.0 completed the five build steps of ADR-0037. The loop then carried, in one path
of one function, signals on three kinds of input, a scripted PM's skills, links, views and
question, four teams of scripted agents, rules the Studio proposes itself, and a cap on a
theme. Fourteen acceptance conditions were all read from that one run. The owner asked for a
review from first principles: a core that is solid for systematic credit, extended one step
at a time, each step with a rationale and a report.

What is fundamentally true:
- A systematic investment process cannot do without five things. **Time**: a decision at t
  reads only what was public at t. **Counting**: every idea is registered before it is
  judged, and the bar rises with the number tried. **Economics**: a position earns what it is
  paid for carrying risk, loses what the risk costs, and pays to trade. **Accounting**: the
  book's return is the sum of its positions' and of its sources'. **Feedback**: outcomes come
  back late and can withdraw what stopped working. Remove one and what is left is not a
  process that can be trusted with money; everything else is an extension of one of them.
- A part can be understood, and checked, only if it can run alone. At v1.10.0 nothing ran
  without everything: the leverage signal was judged in a family of 27 that included the text
  recipes, and the book's return mixed signals, skills and event rules under a theme cap.
- An extension added before its base is sound inherits the base's weakness. The third of the
  five is the weak one here: every issuer earns the same carry, so an underweight gives up
  nothing and a wrong one costs only its trading (stated in ADR-0042). Sizing, limits and a
  risk model cannot be measured against that. This record does not fix it; it separates the
  core so that the next steps can.

## Options
1. **Leave the loop as it is** and only document which parts are essential. Nothing can then
   be run or checked alone, which is the problem.
2. **Delete the extensions.** The smallest code. It throws away parts that pass their
   conditions and that the design still wants, to be written again later.
3. **A new, separate core package.** Two loops to keep in step; the extensions would be
   proven on a loop that is not the one extended.
4. **One loop with switches**: the same `run_seed`, with each extension run only when named,
   and each bringing its own acceptance conditions.

## Decision
Option 4. The extensions are called **rings**. The core is the default; `--rings all` is the
loop as it ran at v1.10.0.

| | Runs | Acceptance conditions (numbered as at v1.10.0) |
|---|---|---|
| **Core** | The world; the store cut at t; the Forge's 22 recipes on the financial fields (the leverage cause and ten decoys, level and change); Signal Search and the judge; the book with its position and turnover limits and costs; Outcomes, one account per source, the live check that withdraws | 1 factor found, 2 decoys, 3 no-cause world, 4 traces on time, 5 return after costs, 6 not withdrawn while the cause holds, 7 withdrawn when it stops, 11 accounts sum to the book, and the first part of 13: every team's trials registered and ended |
| Ring `inputs` | The 5 recipes on the spread series and the text | 12; 10 |
| Ring `pm` | The scripted PM's notes in the store: skills audited, links, views, one question | 8; 9 and 10; with `events`, 13 whole; without, its no-cause part |
| Ring `events` | The Event Impact Study and the rules it proposes | 9 and 10; with `pm`, 13 whole; without, its event bars and its no-cause part |
| Ring `theme-cap` | The risk model's cap on a theme's active weight | 14 |

The five truths and the core's nine conditions: time, 4; counting, 1 to 3 and the teams'
trials; economics, 5; accounting, 11; feedback, 6 and 7.

**How a ring is off.** It leaves no trace in the run: the PM's notes are not put in the
store; the Event Impact Study is not called; the Idea agent's proposals outside the financial
fields are dropped before they are registered, so they are not trials; no theme is handed to
the risk model, and no text is read again masked. Nothing is computed and then ignored. The
verdict still lists a ring's counts, as zeros, when the ring did not run.

**Condition 13 is split when its two rings are not both on.** It bundles four checks: the
four teams complete, the true event hypothesis approved in at least 13 seeds, the decoy one
in at most 2, and no event hypothesis or answer approved in more than 2 seeds with no cause.
With `pm` and `events` together it applies as written. Otherwise each check applies to what
ran, as up to three conditions with the same bars: every team of the rings that ran
registered and ended its trials (always, so the core has it for Signal Search); the two
event bars (with `events`); the no-cause bar (with either). Without this a run of `events`
alone could approve the decoy rule in every seed and pass.

**Conditions 9 and 10.** Condition 9 (no insight reads ahead) applies when anything fires
insights: the PM's skills or the Studio's rules. Condition 10 (the factor's own account)
applies when any ring adds a source to the book, `inputs` included: in the core the book is
the factor's alone and condition 5 already says what 10 would, but with any other source
condition 5 could be met without the factor (the reason ADR-0039 gave for condition 10).

**The verdict checks what it is asked about.** A run summary names its rings, and `accept`
refuses runs whose rings are not the ones it was given: asked about the core, it will not
read six conditions out of an all-rings run by leaving them unchecked. A summary written
before this record names no rings and counts as having run them all. One count of the
verdict keeps its old name, `runs_with_four_complete_teams`, so that the all-rings verdict
stays equal to v1.10.0; it now counts the runs whose expected teams are complete, and reads
60 in the core, where one team runs.

**The bars are not changed.** Every condition keeps its bar and its text. The verdict is over
the conditions of the rings that ran, and names them (`rings` in `acceptance.json`).

**What is not changed**: no stage, contract, constant or number of the world. The mock world
still writes its spread, text, themes and shocks whatever runs; a ring decides who reads them.

## Results
Nothing was tuned: no bar, constant or rule was changed. Seeds 0-19 were run twice in each
configuration, before and after a review of the change (below), with equal results.

**All rings, seeds 0-19** (run `20261126_v1110_all_b`, about 7 minutes), against the accepted
run of v1.10.0 (`20261123T0240_v1100`): the verdict and every field of the 60 run summaries
are equal; the only difference is the new key `rings`. The switches change nothing when all
are on.

**Core, development seeds 100-119** (`20261126_v1110_core_dev100`, about 2 minutes), then
**core, seeds 0-19** (`20261126_v1110_core_b`, about 2 minutes): the nine conditions hold in
both. The development run was made before the review below and its file lists eight; the
nine are its run summaries read again by the present `accept`.

**Changed after the first runs, on review, with no result changed.** As first built the
core had eight conditions: condition 13 applied only with both of its rings, condition 10
only with `pm` or `events`, `accept` trusted the rings it was told, and the core read every
text again masked. The review found that a single ring could then pass unchecked. The split
of 13, the wider condition 10, the check in `accept` and the skipped reading were added, and
both configurations run again: every field of the run summaries is equal to the first runs
(`20261126_v1110_all`, `20261126_v1110_core`) except the core's count of texts read. The
ninth core condition was therefore added after its result was known; it is an identity of
the ledger (registered = ended, families closed), and it held in all 60 runs of the core on seeds 0-19, both times.

| Seeds 0-19 | Core | All rings (= v1.10.0) | Bar |
|---|---|---|---|
| Conditions that apply, and hold | 9 of 9 | 14 of 14 | all |
| Runs whose teams registered and ended every trial | 60 of 60 | 60 of 60 | all |
| Trials in the signal family | 22 | 27 | |
| Leverage signal approved | 16 of 20 | 20 of 20 | at least 13 |
| Decoys among approvals | 0 of 16 | 0 of 78 | at most 10% |
| No-cause world: seeds with an approval | 0 | 0 | at most 2 |
| Outcomes on time / early | 40,521 of 40,521 / 0 | 69,328 of 69,328 / 0 | all / 0 |
| Seeds above zero after costs | 16 | 20 | at least 13 |
| Withdrawn although the cause holds | 2 | 2 | at most 2 |
| Withdrawn where the cause stops | 16 | 20 | at least 13 |
| Largest gap between accounts and book | 4.1e-16 | 4.1e-16 | 1e-9 |
| Book before costs, 20 seeds | 0.276 | 0.403 | |
| Costs (share of the above) | 0.066 (24%) | 0.088 (22%) | |
| Median after costs | 1.22% | 1.67% | |
| Lowest seed after costs | 0.00% | 0.91% | |
| Median where the cause stops | -0.15% | 0.60% | |

**The leverage signal is approved less often alone than in company.** Its p-value is the
same in both runs, seed by seed. Benjamini-Hochberg approves the k smallest p-values when the
k-th is at most k x 0.10 / m (and each is below 0.025 on its own, as all of these are). Alone among 22, the leverage signal must reach 0.10 / 22 =
0.0045. Among 27 with the spread-change, spread-momentum and tone recipes, which read the
same cause, it is fourth in seeds 0, 1 and 12 and must reach 4 x 0.10 / 27 = 0.0148, and
second in seed 5, where it must reach 2 x 0.10 / 27 = 0.0074. Its p-values in those four
seeds are 0.0142, 0.0128, 0.0057 and 0.0072: approved in the all-rings run, not in the core. This is the procedure working as defined: it controls the
share of false approvals, so the more true signals a family holds, the easier each passes.
ADR-0040 stated the mechanism when the recipes were added and noted one seed (seed 0) where
it changed the leverage recipe's verdict. It was overlooked when this record was first
drafted, which said the smaller family would have the lower bar; the run measures it as four
seeds of 20.

**The core's book is the leverage signal's alone.** It has one account, in the 16 seeds
that approve it; the 4 other seeds hold nothing and end at exactly zero. The cause stops at
the first turn, which is when the family is judged, so the same 16 seeds approve the signal
where it stops and withdraw it there. Conditions 1, 5 and 7 are therefore one fact in the
core, counted three times: nine conditions hold, on fewer than nine independent checks. Two conditions sit at their bar or near it: withdrawn although
the cause holds in 2 (the bar), and 16 against a bar of 13 on three others.

**Where the cause stops the core loses a little** (median -0.15%): the signal is approved on
its history, trades, and is withdrawn only after three years of outcomes. In the all-rings
run the skills and event rules, whose cause does not stop, cover this.

## Consequences
- The core can be run, read and reported alone, and each ring alone on top of it. The next
  steps change the core (the world's economics first) with the rings off, and a ring is
  switched back on, and its conditions run again, once the core under it has settled.
- A ring that is off is not checked. `--rings all` must still be run when a change could
  reach a ring, and before a ring is relied on again.
- The reproduce commands in ADR-0038 to ADR-0041 were written when the whole loop was the
  default. They now need `--rings all` to run the whole loop; a record's own numbers
  reproduce only at its commit, as before.
- Only the core and all rings were run on 20 seeds. A single ring's verdict is defined and
  tested on hand-built results, and each ring runs alone on one development seed, but no
  single ring has an acceptance run. The theme cap alone may never bind on a book of
  leverage positions, and would then fail condition 14 by its second half.
- A ring is not to be justified by what it does to a core number. The `inputs` ring lifts
  the factor's approvals from 16 to 20 through the shared family (above); that is an effect
  of the procedure, and the core is reported with the rings off for this reason.
- Limits. The rings are switches in one function, not separate packages: a ring's code still
  lives in the stage it extends (`explore.audit`, `invest.theme_limit`). The core's numbers
  are not those of the all-rings run: the two are different experiments on the same seeds,
  and a ring can change a core result through the family it shares with it (above).
  The core still has the weak economics described above.
- The core passes with less room than the full loop did: 16 of 20 against a bar of 13, and
  the false-withdrawal count at its bar. A change to the core that costs four of the 16
  seeds fails, and one more false withdrawal fails.
- Revisit if two rings come to depend on each other in more than an acceptance condition
  (then they are one ring), or if a ring's code grows enough to need its own module.
