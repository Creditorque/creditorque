# 0041 — The Studio works on hypotheses, in teams picked from a catalogue of agents

Status: accepted    Date: 20261122T2019

## Context
Step 4 of ADR-0037 (system v1.9.0 after ADR-0039). The Studio was one Idea agent proposing
the Forge's recipes and an `audit` of the PM's skills, each wired by hand to the judge. The
design asks for: a hypothesis as the unit of work, a catalogue of seven agents, three
predefined teams, a team picked from the catalogue, and condition 13: the four teams run with
every trial registered, and a true event hypothesis is approved in at least 13 of 20 seeds.
Its named risk: 112 quarters may hold too few events to test an event hypothesis; the design
says the shock setting is made on development seeds and a shortfall is said before the run.

What is fundamentally true:
- A verdict is only as good as the count of what was tried. If a team may hold any agents in
  any order, the one thing that must not depend on its make-up is that every hypothesis it
  takes up is registered before its forecast exists and ends in the ledger.
- A team that is data can be checked before it runs. A team that is code can only be read.
- What a team approves is not one kind of thing. A signal and a rule move the book; an answer
  to a question informs the person who asked. Trading on an answer nobody asked to trade on
  would give the PM's curiosity the same weight as a tested signal.
- An event hypothesis is tested by events, not by rows. One theme has 10 exposed issuers and
  a median of 8 shocks in the tested span. The judge needs both of its tests at 0.025: a
  sign-flip over yearly blocks, which cannot get there with 5 or fewer blocks that hold a
  firing, and a t-test clustered by issuer, here on 10 clusters. A rough count of how noisy
  one shock is: at a hazard of 0.3 it hits 2 or fewer of the 10 with probability 0.38, and
  with a forecast near 0.4 against a reference near 0.05 such a shock scores worse than the
  reference (the break-even share is 0.225).

## Options
For the agents:
1. **Classes with a common interface**, one per agent, composed at run time.
2. **Catalogue entries as data, the code as methods on the Studio that read and add to one
   record of work.** A team is a tuple of names.

For what the Event Impact Study's approvals do:
1. **Report only.**
2. **Trade as an approved skill does**: the approved hypothesis becomes a rule the Knowledge
   Engine runs, its insights reach Systematic Credit as scores, it has an account and can be
   withdrawn on its live record.

For the shortfall found on development seeds (below):
1. **Record condition 13 as not met** and go on.
2. **Change the test** for event hypotheses (count events, not yearly blocks).
3. **One parameter of the world**: the chance that a shock downgrades an exposed issuer, 0.3
   to 0.5, from the rough count above (a shock then hits 2 or fewer of 10 with probability
   0.055): an estimate made once, not a search, then checked on development seeds, with all
   thirteen conditions run again.

## Decision
Option 2, option 2 and, decided by the owner after the first development run, option 3.

**Hypothesis** (`contracts.Hypothesis`): `id`, `kind` (signal or event), `statement`,
`prediction`, `test`, `params` (a recipe of the Forge, or a rule: themes, window in quarters,
condition), `source` (the agent or the note that proposed it). One hypothesis is one trial.

**Catalogue** (`flywheel/teams.py`), seven scripted agents:

| Agent | Does | Hands on |
|---|---|---|
| Idea | One signal hypothesis per recipe of the Forge | signal hypotheses |
| Event Reader | One event hypothesis per theme whose exposures are published (it does not read the PM's notes) | event hypotheses |
| Knowledge Retriever | The labelled history of each event hypothesis, from the knowledge layer | rows |
| Signal Builder | Has the Forge make the history of each signal hypothesis | rows and a forecast |
| Analyst | Walk-forward forecast of each event hypothesis from the rates measured in its past | a forecast |
| Evaluator | Registers every hypothesis, closes the family, judges it whole | verdicts |
| Reporter | One line per hypothesis | the report |

**Teams.** A team is an ordered tuple of catalogue names. `teams.check` refuses a name not in
the catalogue, a name twice, a team without the Evaluator or the Reporter, and a Reporter
before the Evaluator, before anything is registered. Each agent acts once, in order, on one
`Work`. A hypothesis for which no agent of the team made a forecast is still registered and
ends as failed, so a badly picked team shows in the ledger instead of vanishing. Each team's
trials are one family with its own Benjamini-Hochberg step. A team picked for a question
may not hold the Idea agent or the Event Reader: it answers what was asked, so nothing it
approves is a spec or a rule that could trade, and it takes no trial from a standing team.
`check` does not test that an agent comes after the one whose output it reads: an Analyst
listed before the Knowledge Retriever makes no forecast, and the trial ends as failed.

| Team | Agents | Family | Hypotheses in a run | What an approval does |
|---|---|---|---|---|
| Signal Search | Idea, Signal Builder, Evaluator, Reporter | `<seed>` | 27 recipes | The spec is scored by the Forge and traded |
| Skill Audit | Knowledge Retriever, Analyst, Evaluator, Reporter | `<seed>.skills` | the PM's 3 skills | The skill's insights are traded |
| Event Impact Study | Event Reader, Knowledge Retriever, Analyst, Evaluator, Reporter | `<seed>.events` | `event-energy` (true), `event-trade` (decoy) | The rule fires insights and is traded as a skill is |
| Picked by the PM | from the PM's note: Knowledge Retriever, Analyst, Evaluator, Reporter | `<seed>.ask.<question>` | "on its own, is a shock on rates followed by more downgrades?" (true) | An answer for the PM; never traded |

Signal Search and Skill Audit register the same trials, with the same parameters, as `run`
and `audit` did in v1.8.0; only the path through the code changed. The PM's question is a new
note of kind `question`; the Knowledge Engine reads it into a `Question`.

**Condition 13**, fixed before the first development run: in every seed of the three worlds
the four teams judged, each with every hypothesis it reports registered as a trial that
ended, in closed families; the hypothesis on the real published theme is approved in at least
13 of 20 seeds; the one on the decoy theme in at most 2; in the world with no cause at most 2
seeds approve an event hypothesis or answer the question with yes. The last two are stricter
than ADR-0037's wording. The first half holds by construction unless a report line is lost
or a trial is left open (the Evaluator registers what it judges): what it can catch is a
team that did not judge. That the condition was fixed before the first run is this record's
statement; the repository cannot show it.

**The first development run failed it, and one parameter was changed.** Seeds 100-119 at
`shock_hazard = 0.3`: the four teams complete in 60 of 60 runs, `event-energy` approved in 11
of 20, the decoy in 0. Where it was turned down the measured rates were 33% to 46% where the
rule fired against 3% to 9% where it did not; the p-values were 0.05 to 0.64. Counted afterwards on the saved forecasts: 14.8% of the
yearly blocks that hold a firing counted against the hypothesis; two of the nine seeds had 5
or fewer such blocks and could not pass whatever the effect; in one (seed 114) the sign-flip
test passed and the issuer test did not. The PM's true
skill, which pools two themes and so has twice the shocks, was approved in 18. The owner chose
option 3. At 0.5 the same seeds give 17 of 20, with 5.9% of such blocks against (9.6% on
seeds 0-19). Both runs are kept:
`data/flywheel/runs/20261123T0125_v190_dev100` (0.3) and
`data/flywheel/runs/20261123T0150_v190_dev100_h05` (0.5); the stamps in these names are
labels, not the times of the runs. One value was tried after the
failure; this is one tuning trial and is counted as such here. The change makes the event
cause larger for every component: downgrades are about 8.0% a year (6.9% before), and every
number below is from a world that is not the world of ADR-0040.

Seeds 0-19 were then run once, at 0.5
(`data/flywheel/runs/20261123T0205_v190`, untracked like every run).

| | Development seeds 100-119, hazard 0.3 | The same, hazard 0.5 | Acceptance seeds 0-19, hazard 0.5, run once |
|---|---|---|---|
| Runs (of 60) in which the four teams are complete | 60 | 60 | 60 |
| Trials registered a seed: Signal Search, Skill Audit, Event Impact Study, picked | 27, 3, 2, 1 | 27, 3, 2, 1 | 27, 3, 2, 1 |
| `event-energy` approved | 11 | 17 | 16 (not in seeds 0, 1, 4, 16) |
| `event-trade` (decoy) approved | 0 | 0 | 0 |
| No-cause world: seeds with an event hypothesis or a yes | 0 | 0 | 0 |
| The PM's question answered yes (true; in no condition) | 7 | 17 | 19 |
| The PM's true skill approved | 18 | 20 | 20 |
| Leverage recipe approved; withdrawn although the cause holds | 20; 0 | 19; 1 | 20; 2 (the bar is 2) |
| Condition 13 | fails | holds | holds |
| The other twelve conditions | hold | hold | hold: spread 19, tone 20, no decoy among 78 approvals, no-cause world 0, 24,282 insights none late, active return after costs above zero in 20, factor's account above zero in 20, largest gap 4.1e-16, factor withdrawn in 20 where the cause stops, traces 67,063 / 67,063 |

In the four seeds that turned `event-energy` down the rate where it fired was 50% to 55%
against 2% to 7% where it did not, with p-values of 0.027 to 0.19. Seed 16 has too few
blocks with a firing; seed 0 has 9 shocks, passes the sign-flip test (0.016) and fails the
issuer test (0.027). Where the leverage cause stops, seed 0's history differs after quarter
68 and it passes (0.023): 17 seeds approve the rule there.

Accounts over seeds 0-19, as a share of NAV summed over the 20 seeds:

| Source | Seeds with an account | Above zero after costs | Median after costs | Before costs | Costs |
|---|---|---|---|---|---|
| The PM's true skill | 20 | 20 | 1.04% | 0.254 | 0.005 |
| Spread change | 19 | 19 | 0.67% | 0.157 | 0.029 |
| Text tone | 20 | 20 | 0.55% | 0.146 | 0.030 |
| Leverage change | 20 | 20 | 0.39% | 0.100 | 0.017 |
| `event-energy` (the Studio's rule) | 16 | 16 | 0.29% | 0.055 | 0.001 |
| The narrowed skill | 14 | 14 | 0.28% | 0.048 | 0.001 |
| Spread momentum | 19 | 19 | 0.06% | 0.019 | 0.004 |

The book earns 0.780 of NAV before costs over the 20 seeds and pays 0.088; the median after
costs is 3.43%, and 1.82% where the leverage cause stops. These are not comparable with
ADR-0040's 0.553 and 2.35%: the event cause is two thirds larger. On development seeds, where
both hazards were run with this code, the book earned 0.549 before costs at 0.3 and 0.723 at
0.5. What the Studio's own rule added cannot be read from its account: it shares every
position with the PM's skill, which fires on the same issuers. No approved rule was withdrawn
in any seed of any world; where the leverage cause stops the event cause goes on, and the
rule stays approved in the 17 seeds that approved it there.

Versions: Mock World 0.7.0, Knowledge Engine 0.5.0, Autonomous Agent Studio 0.6.0, system
1.9.0.

Reproduce: `uv run python -m flywheel.run --seeds 20 --first-seed 100 --accept` (development)
and `uv run python -m flywheel.run --seeds 20 --accept` (about 7 minutes each on 8 cores; 5
before this step).

## Consequences
- A new kind of research is a new tuple of names, and the count of trials does not depend on
  who is in the team.
- The Studio now produces three kinds of output: something traded and watched (a spec, a
  skill, a rule), and an answer.
- Limits. Every agent is a script; none is a language model, writes code or talks to another.
  The catalogue is seven fixed entries and the picked team in the run has the same members as
  Skill Audit: what is picked is the list and the question, and the tests run other lists.
  `event-energy` and the PM's skill fire on the same issuers after a shock on energy and
  share those positions equally: a second source on a cause already traded, as in ADR-0040.
  The Event Reader cannot see the theme whose links only the PM holds. An event hypothesis
  looks back 4 quarters because the label horizon is 4; the lag of the planted effect is 4
  too, and a reader that had to find the window would need more trials. One question is
  asked, at the first turn; an answer is never checked again on a live record. Each question
  is a family of one, so k questions are k tests with no correction between them, and a
  question is judged at 0.025 where `event-energy`, in a family of two, needs about 0.0125. The event
  cause was made stronger to pass this step: a theme of 10 issuers at a hazard of 0.3 remains
  a case this judge often cannot settle in 112 quarters, and neither a test that counts
  events instead of yearly blocks nor a larger theme was tried.
- Revisit if an agent is to be a language model (its proposals then need the same cap and
  controls as the `claude -p` Idea agent); if answers should be re-checked; if teams are to be
  built by a PM in an interface.
