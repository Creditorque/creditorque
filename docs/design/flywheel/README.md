# Flywheel prototype design: versioned snapshots

Standalone HTML snapshots of the flywheel prototype design (mock data only), one file per
language per version. Snapshots are never edited: a change ships as a new file with a new
timestamp and version. Naming: `<YYYYMMDDTHHMM>_v<A.B.C>_flywheel_prototype_<lang>.html`,
US Eastern time, as in `CHANGELOG.md`.

The whole flywheel prototype has one version, `A.B.C`, in [`VERSION`](VERSION); components are
not versioned separately until one is split out as its own platform. The `flywheel/` package,
once it exists, reads this file. It is separate from the repository release version in
`pyproject.toml`, which covers the real-data pipelines.

| Part | Bumps when |
|---|---|
| A major | A contract field is removed or renamed (from 1.0.0 on) |
| B minor | A component, a contract field, or a scope change (before 1.0.0, removals too) |
| C patch | Wording or a fix, no contract change |

`make flywheel-version PART=minor` increments `VERSION`, resets the lower parts and prints the
new snapshot stem. 1.0.0 is the walking skeleton passing its acceptance test. Open a file in a browser; the Mermaid diagrams render
only where Mermaid is available (the published page), otherwise they show as source.

| Version | File | Status | Summary |
|---|---|---|---|
| 20261121T2020_v0.2.0 | [en](20261121T2020_v0.2.0_flywheel_prototype_en.html) | Draft, awaiting sign-off | Simplicity review: Know cut to one read function, one kernel clock replaces the Invest simulator, Brier computed once (in Learn), thesis and PM rating out of the contracts, acceptance fixed (turn t+4, rates over 20 seeds), versioning section |
| 20261121T2011_v0.1.0 | [en](20261121T2011_v0.1.0_flywheel_prototype_en.html) | Superseded by v0.2.0 | Three first principles, five contracts, per-component v0 scope, build order, four open decisions |
