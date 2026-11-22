# 0037 — A new stage order, a PM in the loop, and the parts of each stage named

Status: accepted    Date: 20261122T1556

## Context
System v1.4.0 runs end to end and passes seven acceptance conditions. Read against the
platform's design goals, three components are narrower than what they are named for, and one role
is missing:

| Component | The design goal | Built at v1.4.0 |
|---|---|---|
| Knowledge Engine | A knowledge layer linking issuers, macro themes and market events into structured intelligence, with PM skills and actionable insights | Per issuer, financial facts and the outcomes of past decisions |
| Signal Forge | Predictive signals, primarily from bond time series and unstructured data | A logistic fit on financial fields, run only for specs the Studio passed |
| Autonomous Agent Studio | A catalogue of agent capabilities to pick and combine, predefined teams, and help with research: generate, test and evaluate investment hypotheses | One Idea agent proposing 22 candidate signals |
| Systematic Credit | A systematic investment process | Underweights after costs inside two rails, as one block |
| The PM | The person the platform serves, and a source of knowledge | Absent |

What is fundamentally true: a signal factory that waits for a verdict cannot be a tool the
researcher picks up, so making and judging must be two components with the maker first; what a
PM knows is evidence of the same kind as any other claim, so it is a hypothesis until the one
referee has tested it; and a process is checked part by part only if its parts have names.

## Options
1. **Keep v1.4.0** and widen only the text of the site.
2. **Widen each component in place**, keeping the order Know, Explore, Signal, Invest, Learn.
3. **Reorder, then widen**: Knowledge Engine, Signal Forge, Autonomous Agent Studio, Systematic
   Credit, Outcomes; a PM role with four touch points; Systematic Credit as seven named parts.

## Decision
Option 3, in five build steps, each accepted on seeds 0-19 before the next (Design 08,
"Design for v1.5 to v1.9"). Bars are fixed before each run; parameters are set on development
seeds 100 and up.

- **Order.** The Signal Forge is stage 2 and independent: it owns a list of recipes, makes a
  forecast history and a score for any of them, and gives no verdict. The Studio is stage 3,
  calls the Forge as a tool, and owns all judging, before go-live and after (the live-record
  rule of ADR-0036 moves from the Forge to the Studio unchanged).
- **PM.** Provides notes; receives insights; asks questions and picks a team; oversees
  decisions. The Knowledge Engine digests each note into a skill, a link or a view. A PM's
  insight is a hypothesis until it is tested: an approved skill may move the book by the same
  thresholds as a signal; a view on one issuer is recorded and graded, never traded.
- **Knowledge layer.** Nodes: issuer, macro theme, market event. Links: `exposed_to`, `hits`.
  Every node and link has `available_at`. Skills are data and fire insights that carry their
  evidence path.
- **Systematic Credit.** Seven parts in the usual order of a systematic process: universe,
  alpha model, risk model, cost model, portfolio construction, execution, attribution. Five
  exist and are named; a risk model (active weight per theme, with a cap) and attribution (one
  account per signal and skill, summing to the book) are added. No optimizer.
- **Defaults taken.** Notes follow a template a script reads; text is templated and read by a
  scripted extractor; a language model is an option in both places and never runs in tests.
  The site shows the agent catalogue as a pick-your-team demonstration.

| Step | What | Acceptance | System |
|---|---|---|---|
| 0 | Site: new order, the PM, the parts of each stage | Read the pages | unchanged |
| 1 | Reorder the code | The seven conditions give the same numbers as v1.4.0 | v1.5.0 |
| 2 | Scripted PM, digest, knowledge layer, playbook, insights | Conditions 8, 9: the true skill approved in at least 13 of 20 seeds and the decoy skill in at most 2; no insight reads ahead | v1.6.0 |
| 3 | Forge reads spreads and text | Condition 10: the spread recipe and the tone recipe each approved in at least 13 of 20; decoys at most 10% of approvals | v1.7.0 |
| 4 | Studio: hypothesis, catalogue, three teams, pick your own | Condition 11: four teams run with every trial registered; a true event hypothesis approved in at least 13 of 20 | v1.8.0 |
| 5 | Systematic Credit in seven parts; risk model and attribution | Condition 12: the theme cap is never breached; the accounts sum to the book in every seed and turn | v1.9.0 |

## Consequences
- Step 1 moves responsibilities and changes no method, so it must reproduce v1.4.0 exactly;
  any difference is a bug.
- From step 2 the mock world draws more random numbers, so seeds 0-19 are new worlds and the
  first seven conditions are run again on them with their bars unchanged.
- Each family the referee judges grows as recipes, skills and hypotheses are added, and the
  Benjamini-Hochberg bar rises with it. Each team's trials are one family.
- The 13 of 20 and 2 of 20 bars are the conventions of ADR-0034, reused.
- Module names stay (`know`, `signals`, `explore`, `invest`, `learn`), as do the component
  version files; the stage names on the site and in the text are the five above.
- Five steps on a prototype meant to stay small: each adds one idea and at most two
  conditions, and any step can be the last.

## Revisit if
A step cannot meet its bar on development seeds without tuning beyond one parameter; 112
quarters hold too few events to test an event hypothesis; a reader needs an optimizer to
take Systematic Credit seriously.
