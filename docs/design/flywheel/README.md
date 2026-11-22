# Flywheel prototype design: versioned snapshots

Standalone HTML snapshots of the flywheel prototype design (mock data only), one file per
language per version. Snapshots are never edited: a change ships as a new file with a new
timestamp and version. Naming: `<YYYYMMDDTHHMM>_v<A.B.C>_flywheel_prototype_<lang>.html`,
US Eastern time, as in `CHANGELOG.md`.

The system version `A.B.C` in [`VERSION`](VERSION) names each snapshot. Each component also has
its own `A.B.C` in `VERSION.<component>`, because components are deepened one at a time and each
needs its own history. A component's version moves only when that component changes; a contract
belongs to the component that produces it. The system version moves on every snapshot, by the
largest part any component moved, or by a patch when only text outside the components changed.
The `flywheel/` package does not read these files; they version its design. They are separate from the repository
release version in `pyproject.toml`, which covers the real-data pipelines.

| Part | Bumps when |
|---|---|
| A major | A contract field is removed or renamed (from 1.0.0 on) |
| B minor | A component, a contract field, or a scope change (before 1.0.0, removals too) |
| C patch | Wording or a fix, no contract change |

Per snapshot: `make flywheel-component C=<component> PART=<part>` for each changed component,
then `make flywheel-version PART=<largest part>`, which prints the new snapshot stem. System 1.0.0
is the walking skeleton passing its acceptance test. Open a file in a browser; the Mermaid
diagrams render only where Mermaid is available (the published page), otherwise they show as source.

## Components

| Component | File | Version | Changes |
|---|---|---|---|
| Mock World (L0) | [`VERSION.world`](VERSION.world) | 0.5.0 | 0.5.0 (system v1.6.0): three macro themes of 10 issuers, dated shocks, exposure and event records; in the fourth quarter after a shock on a real theme each exposed issuer is downgraded with probability 0.3, on top of the leverage cause, so downgrades are about 6.9% a year; a scripted PM (`pm.py`) provides notes (ADR-0038); 0.4.0 (system v1.4.0): a run's world is 112 quarters; `Truth.stop_q`, a cause that stops at a given quarter (ADR-0036); 0.3.0 (system v1.1.0): a run's world is 80 quarters (the generator's default stays 40); an optional issuer effect, off by default; 0.2.2 (system v1.0.0): the planted cause is b = 6, a = −7.8834 (ADR-0029); 0.2.1 (system v0.2.2): a quarter-q downgrade is driven by the change to q−1 and falls after its report, so the cause is public first; 0.2.0 baseline |
| Shared kernel (L1) | [`VERSION.kernel`](VERSION.kernel) | 0.4.2 | 0.4.2 (system v1.6.0): `panel_dates`, the resolved decision dates, shared with the skills' history; 0.4.1 (system v1.4.0): the store checks new source ids by set lookup (an append was rebuilding the whole set); 0.4.0 (system v1.1.0): the kernel's Evaluator is the package's own `judge.py`, with its own ledger and point-in-time helper (ADR-0034); 0.3.0 (system v0.3.0): built the clock and one feature and label definition (`panel`) shared by Explore and Signal; 0.2.1 (system v0.2.2): store appends carry the clock time and cannot back-date a record; 0.2.0 baseline |
| Knowledge Engine (`know`, stage 1) | [`VERSION.know`](VERSION.know) | 0.4.0 | 0.4.0 (system v1.6.0): `digest` (PM notes into skills, links, views), the knowledge layer (`layer`, `reach`), `insights` with evidence paths, a skill's history and measured rates, records of insights and views; contracts `Skill`, `Insight`, `View` (ADR-0038); 0.3.0 (system v1.4.0): `spec_records`: each spec's live record in blocks, the `SpecRecord` contract (ADR-0036); 0.2.0 baseline |
| Autonomous Agent Studio (`explore`; stage 3 since system v1.5.0, stage 2 before) | [`VERSION.explore`](VERSION.explore) | 0.5.0 | 0.5.0 (system v1.6.0): `audit`: the PM's skills judged in a family of their own, each only where it fires and against the same issuers when it did not; approved skills withdrawn by the same live check (ADR-0038); 0.4.0 (system v1.5.0): judges each spec on the forecast history the Signal Forge makes; owns the live check that withdraws a spec after 3 consecutive blocks at or below zero (ADR-0037); 0.3.0 (system v1.1.0): judged by `judge.py` in one call per family; first judgement at quarter 68; 0.2.1 (system v0.3.0): a family is registered whole once every spec has the history, and a crash fails its open trials; 0.2.0 baseline |
| Signal Forge (module `signals`, version file `signal`; stage 2 since system v1.5.0, stage 3 before) | [`VERSION.signal`](VERSION.signal) | 0.5.0 | 0.5.0 (system v1.5.0): independent of the Studio: `recipes`, `history`, `score` for any recipe, no verdict; the suspension rule moves to the Studio (ADR-0037); 0.4.0 (system v1.4.0): `Score.ref`; reads Know's record and suspends a spec after 3 consecutive blocks at or below zero (ADR-0036); 0.3.0 (system v0.3.0): `Score.fact_ids`, the facts each feature used; 0.2.0 baseline |
| Systematic Credit (`invest`, stage 4) | [`VERSION.invest`](VERSION.invest) | 0.5.1 | 0.5.1 (system v1.3.1): cost 10 bp per leg (was 25 bp), so the entry is 0.10; 0.5.0 (system v1.3.0): two thresholds from the cost of a round trip: enter above 0.175, restore below 0.05, no trade in between; 0.4.0 (system v1.2.0): the book is fully invested, so `Decision.cost` covers the trade and its funding leg (ADR-0035); 0.3.0 (system v0.3.0): `Decision.cost`; reasons are the specs and facts behind the trade; N is the universe known at t; 0.2.0 baseline |
| Outcomes (`learn`, stage 5) | [`VERSION.learn`](VERSION.learn) | 0.6.0 | 0.6.0 (system v1.6.0): grades every insight and every PM view a year later (ADR-0038); 0.5.0 (system v1.4.0): appends each resolved score's loss difference to the PIT store (ADR-0036); 0.4.0 (system v1.2.0): settles the book each turn into an active return after costs (ADR-0035); 0.3.0 (system v0.3.0): resolves at the start of the turn, before Know, and appends traces to the PIT store; 0.2.0 baseline |

Every component starts at 0.2.0, the system version when component versions began (system
v0.2.1). When a component changes, add `<new version> (system v<A.B.C>): <what changed>` to the
front of its Changes cell.

## Snapshots

| Version | File | Status | Summary |
|---|---|---|---|
| 20261122T1647_v1.6.0 | no snapshot file: [Design 08](../08_flywheel_prototype.md) is the current text | Current; passes acceptance with nine conditions | A scripted PM, a knowledge layer and skills (ADR-0038, step 2 of ADR-0037); an event cause on top of the leverage cause; acceptance on seeds 0–19, run once: true skill approved in 18 / 20, decoy skill in 0, 16,342 insights with no record read ahead; factor 18 / 20, no decoy pass, no-cause world 0 / 20, traces 60,194 / 60,194, active return after costs above zero in 19 / 20, factor suspended in 0 / 20 and in 18 / 20 where the cause stops |
| 20261122T1605_v1.5.0 | no snapshot file: [Design 08](../08_flywheel_prototype.md) is the current text | Superseded by v1.6.0; passes acceptance with numbers identical to v1.4.0 | The stages reordered (ADR-0037, step 1): Knowledge Engine, Signal Forge, Autonomous Agent Studio, Systematic Credit, Outcomes; the Forge independent and without verdicts, the Studio owning the live check; acceptance on seeds 0–19 identical to v1.4.0 in every output |
| 20261122T1230_v1.4.0 | no snapshot file: [Design 08](../08_flywheel_prototype.md) is the current text | Superseded by v1.5.0; passes acceptance with the two suspension conditions | The loop closes (ADR-0036): live record per spec in blocks, suspension after 3 at or below zero, 112-quarter run, a world whose cause stops; acceptance on seeds 0–19: factor suspended in 1 / 20 seeds of the world and 19 / 20 where the cause stops; factor 19 / 20, no decoy pass, no-cause world 0 / 20, traces 49,726 / 49,726, active return after costs above zero in 19 / 20 |
| 20261122T1216_v1.3.1 | no snapshot file: [Design 08](../08_flywheel_prototype.md) is the current text | Superseded by v1.4.0; passes acceptance | Trading cost 10 bp per leg (was 25 bp), entry 0.10; acceptance on seeds 0–19: factor 19 / 20, no decoy pass, no-cause world 0 / 20, traces 3,352 / 3,352, active return after costs above zero in 19 / 20; costs take 25% of the gross |
| 20261122T1158_v1.3.0 | no snapshot file: [Design 08](../08_flywheel_prototype.md) is the current text | Superseded by v1.3.1; passes acceptance | Invest enters above the break-even of a round trip (0.175) and restores below the base rate (0.05); acceptance on seeds 0–19: factor 19 / 20, no decoy pass, no-cause world 0 / 20, traces 385 / 385, active return after costs above zero in 19 / 20; costs take 35% of the gross |
| 20261122T1111_v1.2.0 | no snapshot file: [Design 08](../08_flywheel_prototype.md) is the current text | Superseded by v1.3.0; passes acceptance with the active-return condition | Active return of a fully invested book after costs (ADR-0035); acceptance on seeds 0–19: factor 19 / 20, no decoy pass, no-cause world 0 / 20, traces 5,071 / 5,071, active return after costs above zero in 17 / 20 (F82) |
| 20261122T1038_v1.1.0 | no snapshot file: [Design 08](../08_flywheel_prototype.md) is the current text | Superseded by v1.2.0; stands alone and passes acceptance | Own judge, 80-quarter run, bar counted per family (ADR-0034); acceptance on seeds 0–19: factor 19 / 20, no decoy pass, no pass in the b = 0 world |
| 20261122T0009_v1.0.0 | [en](20261122T0009_v1.0.0_flywheel_prototype_en.html) | Superseded by v1.1.0; the walking skeleton passed acceptance under the platform's first signal test | World b = 6 and a 13 / 20 bar (ADR-0029); acceptance on seeds 0–19: factor 15 / 20, decoys 3.0%, b = 0 world 2.3%, traces 3,844 / 3,844 at t+4 |
| 20261121T2228_v0.3.0 | [en](20261121T2228_v0.3.0_flywheel_prototype_en.html) | Superseded by v1.0.0; steps 1–2 built | The walking skeleton runs: kernel clock and `panel`, five stages, `Score.fact_ids` and `Decision.cost`; Learn resolves first so the Context at t+4 holds turn t's trace |
| 20261121T2147_v0.2.2 | [en](20261121T2147_v0.2.2_flywheel_prototype_en.html) | Superseded by v0.3.0 | Two fixes from the step 1 review (world: cause public before its effect; kernel: no back-dating) and acceptance scoring that corrects for clustering, with a `b = 0` check |
| 20261121T2114_v0.2.1 | [en](20261121T2114_v0.2.1_flywheel_prototype_en.html) | Signed off (ADR-0028, Design 08); superseded by v0.2.2 | One version per component (`VERSION.<component>`, all at 0.2.0) alongside the system version; no component changed |
| 20261121T2020_v0.2.0 | [en](20261121T2020_v0.2.0_flywheel_prototype_en.html) | Superseded by v0.2.1 | Simplicity review: Know cut to one read function, one kernel clock replaces the Invest simulator, Brier computed once (in Learn), thesis and PM rating out of the contracts, acceptance fixed (turn t+4, rates over 20 seeds), versioning section |
| 20261121T2011_v0.1.0 | [en](20261121T2011_v0.1.0_flywheel_prototype_en.html) | Superseded by v0.2.0 | Three first principles, five contracts, per-component v0 scope, build order, four open decisions |
