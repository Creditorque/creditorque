# Decision records

One file per decision that had real alternatives. A record is never rewritten once accepted; a
change of mind is a new record that supersedes the old one, so the reasoning at each point stays visible.

File name: `NNNN-short-title.md`. Status: `proposed` → `accepted` → (`superseded by NNNN`).

```text
# NNNN — Title
Status: proposed | accepted | superseded by NNNN    Date: YYYYMMDDTHHMM ET
## Context      the problem and the constraints
## Options      each option with its main pro and con
## Decision     what was chosen
## Consequences what becomes easier, what becomes harder, how we will know if it was wrong
```

| # | Decision | Status |
|---|---|---|
| [0001](0001-one-platform-shared-layers.md) | One platform with shared data layer and one referee | accepted |
| [0002](0002-p2-first-owns-contracts.md) | Build the validation engine first; it owns the result contracts | accepted |
| [0003](0003-conservative-available-at.md) | Choose the later timestamp when availability is ambiguous | accepted |
| [0004](0004-equal-weight-composite.md) | Equal-weight factor composite, no fitted weights | proposed |
| [0005](0005-p5-expression-language.md) | p5 hypotheses in a restricted expression language (D3) | proposed |
| [0006](0006-pre-registration.md) | Pre-register thresholds, expectations and success criteria | accepted |
| [0007](0007-pbo-reject-needs-oos-failure.md) | PBO rejects only when the selected strategy fails out of sample | accepted (supersedes the PBO line of 0006) |
| [0008](0008-harden-verdict-against-careless-callers.md) | Harden the verdict against careless callers (quant review 1) | accepted |
| [0009](0009-statistics-against-selective-completion.md) | Statistics that selective completion and family splitting cannot move (quant review 2) | accepted; item 4 failed its test, limit accepted |
| [0010](0010-d1-issuer-level-credit-panel.md) | Bond data plan C: issuer-level credit panel (D1) | accepted; amended by 0011 |
| [0011](0011-real-bond-returns-osbap.md) | Add real bond returns from the open-source TRACE panel, beside plan C | accepted |
| [0012](0012-p1-v0-simplifications.md) | p1 v0 simplifications to Design 03 (no duration terciles, flat cost, exit at 0) | accepted |
| [0013](0013-p4-issuers-and-replay-rule.md) | p4 issuers, sectors (D2), pilot set and replay-event rule | accepted |
| [0014](0014-p4-precision-labelled-by-agents.md) | p4 precision sample labelled by two independent LLM agents | accepted |
| [0015](0015-p4-standard-thesis-and-alert-rules.md) | p4 standard thesis, alert rules and replay expectations (pre-registered) | accepted |
| [0016](0016-p4-masked-replay.md) | p4 masked replay: masking rule and expectations (pre-registered) | accepted |
| [0017](0017-p4-thesis-v2-falsifier-dating.md) | p4 thesis v2: undated periodic-report events are not falsifiers (pre-registered) | accepted |
| [0018](0018-p4-thesis-v3-directed-amendments.md) | p4 thesis v3: only covenant amendments that show distress are falsifiers (pre-registered) | accepted |
| [0019](0019-p4-v3-stronger-masking-check.md) | p4 thesis v3: stronger-masking check of the direction labels (pre-registered) | accepted |
| [0020](0020-p4-stop-thesis-thread-at-v3.md) | p4: stop the single-event thesis thread at v3 (stronger-masking probe had no power) | accepted |
| [0021](0021-p3-event-labels-and-text-source.md) | p3 event labels from full-text search, 6-month horizon, text source D4 (pre-registered) | accepted |
| [0022](0022-p3-one-notice-document-and-llm-prefilter.md) | p3 candidates: one notice document per filing, keyword pre-filter before the LLM (pre-registered) | accepted |
| [0023](0023-p3-reference-labels-and-classifier-choice.md) | p3: an agent-labelled reference set picks the classifier for the 7,100 filings (pre-registered) | accepted |
| [0024](0024-p3-features-models-and-expectations.md) | p3: structured features, two models and the walk-forward, fixed before any fit (pre-registered) | accepted |
| [0025](0025-p3-drop-equity-return-before-fit.md) | p3: drop the equity return (ticker look-ahead) and fix four details before the first fit (pre-registered) | accepted |
| [0026](0026-site-nextjs-static-export.md) | Site: Next.js with static export replaces the hand-written single page | accepted |
| [0027](0027-p1-agent-judgement-fixed-rails.md) | p1: agents judge and build the book; costs, limits and accounting stay fixed code | accepted |
| [0028](0028-flywheel-prototype-scope.md) | Flywheel prototype: standalone package, scripted agents, JSON output, downgrades only | accepted |
| [0029](0029-flywheel-demo-acceptance-bar.md) | Flywheel acceptance: a demonstration bar and a stronger planted cause | superseded by 0034 |
| [0030](0030-flywheel-llm-idea-agent.md) | Flywheel step 4: the Idea agent moves to `claude -p` | accepted |
| [0031](0031-p5-minimum-run.md) | p5 minimum run: one family of 30, three roles, pre-registered expectations | accepted |
| [0032](0032-capability-history.md) | Capability history: release snapshots and a log of end-to-end runs | accepted |
| [0033](0033-p2-signal-test-few-blocks-and-issuers.md) | p2 signal test: a p-value valid with few time blocks and across issuers; calibration protocol fixed before any run | accepted |
| [0034](0034-flywheel-stands-alone.md) | The flywheel stands alone: its own judge, an 80-quarter world, an acceptance bar counted per family (supersedes 0029) | accepted |
| [0035](0035-flywheel-active-return.md) | The flywheel measures what its decisions earned: active return of a fully invested book after costs, one more acceptance condition | accepted |
| [0036](0036-flywheel-live-record-suspension.md) | The loop closes: Learn's resolved scores reach Signal through Know as blocks of one horizon, and three blocks in a row at or below zero suspend a spec; a 112-quarter run, a world whose cause stops, two more acceptance conditions | accepted |
| [0037](0037-flywheel-pm-forge-studio-redesign.md) | Flywheel: new stage order (Knowledge Engine, Signal Forge, Autonomous Agent Studio, Systematic Credit, Outcomes), a PM in the loop, a knowledge layer with PM skills, Systematic Credit in seven named parts; five build steps to system v1.9.0 | accepted |
| [0038](0038-flywheel-pm-skills-and-event-cause.md) | Flywheel step 2: a scripted PM, a knowledge layer and skills judged by the same referee, only where they fire and against the same issuers when they did not; the event cause sits on top of the leverage cause at a fixed lag, so downgrades are about 6.9% a year; conditions 8 and 9 | accepted |
| [0039](0039-flywheel-edge-over-reference-and-attribution.md) | Flywheel step 5a: Systematic Credit trades on a score's edge over its own reference instead of an assumed 5%; every underweight names its sources and Outcomes keeps one account per source, summing to the book; conditions 10 and 11; the build order becomes 5a, 3, 4, 5b | accepted |
| [0040](0040-flywheel-forge-reads-spreads-and-text.md) | Flywheel step 3: the Signal Forge reads a spread series and a quarterly text, both public at the quarter end; 27 recipes in three families; spread = leverage as the market sees it plus noise, not the true hazard; the masked variant is an invariant checked on every text; condition 12 | accepted |
| [0041](0041-flywheel-studio-hypotheses-catalogue-teams.md) | Flywheel step 4: the Studio works on hypotheses (signal or event) in teams, ordered lists of a catalogue of seven scripted agents, refused without the Evaluator before the Reporter; four teams, each one family of trials; an approved event hypothesis trades as a skill does, an answer to the PM's question never; the first development run failed condition 13 (11 of 20) and one world parameter was changed (shock hazard 0.3 to 0.5) | accepted |
| [0042](0042-flywheel-systematic-credit-seven-parts-theme-cap.md) | Flywheel step 5b: Systematic Credit in seven named parts; the risk model scales a theme's active weights so they sum to at most 2.5% of the book (half a turn's turnover, a convention: this world has no loss to size it from); checked on the book after execution; condition 14; the book earns about half of v1.9.0 on the same seeds | accepted |
| [0043](0043-flywheel-core-and-rings.md) | Flywheel: the loop is a core and four rings (`inputs`, `pm`, `events`, `theme-cap`); the core runs by default with nine conditions (eight of the fourteen and the trial count of the thirteenth), a ring runs only when named and adds its own; all rings on reproduces v1.10.0 field for field; alone, the leverage signal is approved in 16 of 20 seeds against 20 with the rings, because Benjamini-Hochberg passes a true signal more easily in a family that holds others | accepted |
| [0044](0044-flywheel-pm-scorecard.md) | Flywheel: the core's book is reported in a PM's units, six numbers from the turn log (active return, tracking error, information ratio, maximum drawdown, turnover, cost share), measured and not judged; core, seeds 0-19: information ratio 1.42 (1.11 from yearly sums), tracking error 0.078% a year, the turnover limit scaling the trades in 86% of turns; the next steps are ordered by a PM's questions | accepted |
| [0045](0045-context-layer-prototype.md) | A Context Layer prototype: Graphiti on FalkorDB, a separate service, a hidden page | superseded in part by 0046 |
| [0046](0046-context-layer-on-the-crediverse-site.md) | The Context Layer page moves to the site; anyone may read, the passcode adds | superseded in part by 0047 |
| [0047](0047-product-name-creditorque.md) | The product is renamed CrediTorque at creditorque.com; the menu is grouped in four items with panels, one sheet on a phone | accepted |
| [0048](0048-context-layer-3d-view.md) | The Context Layer page gets a 3D view (3d-force-graph on three.js), a second view loaded on request; 2D stays the default for reading facts | accepted |
| [0049](0049-site-for-pm-readers.md) | The site is rewritten for PMs and AI team leads: three menu items (Capabilities, Context Layer, Evidence), a short home page and capability pages, the long material in an appendix; every page keeps its address | accepted |
| [0050](0050-context-layer-entity-shapes.md) | Context Layer v0.3.0: entity types by shape as well as colour (2D, 3D, legend), a back trail in the inspector, a richer legend, the 3D view redrawn with solids, fixed-size names and fog | accepted |
| [0051](0051-capability-pages-in-three-tabs.md) | Capability pages in three tabs (Methodology, Experiments, Evaluation); the home page names PMs, quant researchers and leadership, with the AI team as operator; a lessons page split by role | accepted |
| [0052](0052-one-name-context-engine.md) | One name for capability 1, the Context Engine, with a fact graph and decision memory; code names and records unchanged | accepted |
| [0053](0053-slides-on-the-site.md) | Slides at /deck/: ten slides and a technical appendix read from the site data, a present mode, and a PDF printed by headless Chrome (`make deck`) | accepted |
