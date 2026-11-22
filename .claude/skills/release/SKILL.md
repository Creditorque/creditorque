---
name: release
description: Cut a versioned release of this repo — bump version with compact-timestamp prefix, update CHANGELOG, run all checks and the release audit, tag and push. Use when the user says "release", "tag", "cut a version", or "ship vX".
---

# Release

Version format: `<YYYYMMDDTHHMM>_v<MAJOR.MINOR.PATCH>`, US Eastern time (`TZ=America/New_York date +%Y%m%dT%H%M`).

## Steps

1. **Preconditions.** `git status` clean except for the release edits; on `main`; up to date with `origin/main`.
2. **Pick the semver bump** from `CHANGELOG.md`'s last entry and the commits since the last tag
   (`git log $(git describe --tags --abbrev=0 2>/dev/null || git rev-list --max-parents=0 HEAD)..HEAD --oneline`):
   patch = fixes only, minor = new module capability, major = the reviewed v1.0.0 delivery.
3. **Update** `pyproject.toml` `version` and add a `CHANGELOG.md` entry at the top: what changed,
   grouped by module, plus any known limitation introduced. A fix to a delivered version says
   what was wrong and why.
4. **Checks — all must pass, do not skip:**
   - `make lint` and `make test`
   - `sh tests/hooks/test_guard_bash.sh`
   - `make e2e`: every module's reproduce command, the site export and the tests run end to
     end; it exits 1 if any failed, and the run is appended to `reports/capability/runs.jsonl`
     (ADR-0032). Then restore report files that changed only in provenance fields, run
     `make site`, and commit `runs.jsonl` and the site data with the release.
   - run the `release-auditor` agent on the full tree; fix every blocking finding
5. **Commit** `Release <version>`; **tag** annotated `git tag -a <version> -m "<one-line summary>"`.
   Then `make capability && make site` and commit the new release snapshot
   (`site: capability snapshot for <version>`).
6. **Push** `git push origin main` then `git push origin <version>`.
7. **Report** the tag, the CHANGELOG entry, and the audit result to the user.

Never force-push or move an existing tag. A mistake in a released version ships as the next patch.
