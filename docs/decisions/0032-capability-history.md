# 0032 — Capability history: release snapshots and a log of end-to-end runs

Status: accepted    Date: 20261122T0737

## Context
The site shows the platform as it is now. A reader cannot see how it grew: which module
arrived when, how many ideas the referee had judged by each release, or whether every module
still ran end to end at a given commit. The end-to-end runs done at each release (CHANGELOG
"checks") were printed to the terminal and never kept.

## Options
1. Track only from now on: log each end-to-end run, no history before today.
2. Reconstruct history from the release tags only: every release is a tagged commit, so its
   tracked files can be counted with `git` without checking anything out or rerunning it.
3. Both: one snapshot per release tag, read from that tag's tracked files, plus a log of
   end-to-end runs that each record what ran, whether it passed and how long it took.
4. Rerun every module at every old tag to rebuild the run log retroactively. Old tags need
   data caches and LLM caches that may no longer match, so a failure would say little.

## Decision
Option 3. The two records answer different questions and are labelled so they are never read
as the same thing.
- **Release snapshots** (`reports/capability/releases.json`, written by
  `make capability`): for each `<stamp>_v<semver>` tag, counts read from that tag's tracked
  files: modules with a reproduce command (`<package>/run.py`), referee trials (p2 reports, the
  same files the site's Trials page reads), test functions, findings by outcome, decision
  records. These are counts of what was committed, not results of running anything.
- **End-to-end runs** (`reports/capability/runs.jsonl`, appended by `make e2e`): one row per
  run, with the commit, whether the tree was dirty, each reproduce command's exit code and
  seconds, the site export that follows them (the commands rewrite report provenance), the
  pytest summary line, the same counts as a snapshot, and the tracked files the
  run changed (a reproducible module changes none, or only provenance fields). A failed
  command is logged as failed, the run continues, and the command exits 1 at the end. `common.run` fetches from SEC and FRED;
  `--offline` skips it and the row says so.
- The site gets a Progress page that reads both files and recomputes nothing.

## Consequences
- The release skill runs `make e2e` for its end-to-end check and `make capability` after
  tagging, so each release adds one snapshot and at least one run.
- Counts are a proxy for capability: more tests or trials do not mean better research. The
  page shows them next to the verdicts (how many trials passed), so growth in volume is not
  read as growth in results.
- We will know this was wrong if snapshots and runs disagree on the counts at the same
  commit (the counting rules have drifted), or if nobody reads the runs log because the
  per-module verdicts already say everything.
