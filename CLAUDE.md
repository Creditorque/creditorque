# CLAUDE.md — Crediverse

Point-in-time credit research platform on public data. Read `README.md` for the architecture.
This file holds the rules that are easy to break and expensive to get wrong.

## Non-negotiable research rules

1. **Point in time.** Every stored record has `available_at` (first moment it could be known:
   SEC acceptance time, data release time). Decisions at time `t` use only rows with
   `available_at <= t` — use `common.pit.as_of` / `latest_as_of`, never ad-hoc date filters.
   Call `common.pit.assert_no_look_ahead` on every feature matrix before training or backtesting.
2. **One referee.** Every backtest or signal evaluation goes through `p2_research_validation`
   (use the `validate` skill); in the flywheel prototype, through `flywheel/judge.py`. Every trial is logged to the experiment ledger, including failed
   and abandoned ones: DSR and PBO are meaningless if trials are undercounted.
3. **Splits.** Time-ordered only. Purged k-fold with embargo or walk-forward; no shuffled CV.
   Label horizon determines the purge window; state it in code, not just prose.
4. **Report failures.** A signal that fails validation is reported as failed, with the reason.
   Never tune until something passes without counting those tunings as trials.
5. **Transaction costs** are on by default in every backtest; zero-cost runs must be labeled.

## LLM usage

- Calls go through `claude -p` with JSON output validated against a schema (`llm-extract` skill).
  Exception (ADR-0023): bulk classification may use the Anthropic Message Batches API or an
  OpenRouter decision endpoint, with keys from `.env` and the same cache and source-span rules.
- Cache every response on disk keyed by a hash of (prompt template, model input, schema).
- Every extracted fact carries a source span (document id + character offsets or short quote).
- LLM look-ahead: when text features feed a backtest, also run the masked-entity/date variant.

## Data

- Public sources only (SEC EDGAR, FRED, public prices). Follow the `fetch-public-data` skill.
- Raw data, full-text documents and caches stay in `data/` and are never committed.
- Quotes from source documents in reports or the site: short phrases only.
- Secrets and the SEC contact User-Agent come from `.env` (untracked); never hardcode them.

## Neutral content

Tracked files describe a generic research platform. Do not name real organizations or people
other than public data sources, and do not describe who the repository is shared with or why.
The pre-commit hook scans staged files against `.local/denylist.txt`; if it fires, rewrite the
text — never bypass the hook.

## Engineering

- Python ≥ 3.11, uv, ruff (line length 100), pytest. `make test`, `make lint`.
- Each module exposes one reproduce command (`uv run python -m pX_... .run`), documented in its README.
- Statistical functions get tests against known values *and* a defining property
  (e.g. PBO on pure noise averages ≈ 0.5 across seeds).
- Packages: `common` (data layer) ← `p2` (validation) ← `p1`, `p3`, `p4` ← `p5`. Lower layers
  never import higher ones. `flywheel/` stands alone (ADR-0034): it imports none of these and
  has its own judge (`flywheel/judge.py`); `make flywheel-test` runs only its tests.
- Versions: `<YYYYMMDDTHHMM>_v<semver>` (US Eastern) in `CHANGELOG.md`; release via the `release` skill.
- Do not rewrite pushed history.

## Documentation

- Design documents live in `docs/design/` (one per module). Update the design document in the same
  commit as any change to a contract, method or scope it describes.
- Learning notes live in `docs/learn/` (intuition, worked example, check-yourself questions).
  Before building a module, write or update the notes it relies on; while building, add what the
  implementation and results taught to the note's section 8 and its revision log. Never rewrite a
  note to hide an earlier misunderstanding.
- Every design choice and parameter has a stated rationale argued from first principles (what is
  fundamentally true about the problem, the trade-off, and what evidence would change it); a
  number that is only a convention says so. Each design document keeps a "Why these choices" table.
- Diagrams are Mermaid, never ASCII art; layered diagrams read bottom-up (foundation at the bottom). Every design document ends with a glossary
  (term | definition | plain language); add new jargon to it when you introduce it.

## Journal and decisions (the build's evolution is a deliverable)

- After each meaningful step, append an entry to `docs/journal.md` using the `journal` skill:
  a decision, an experiment and its numbers, a failure, a fix, a surprising result, a cut.
  Failures and rejected signals are recorded, never deleted or softened.
- Every idea tried (experiment, method, fix, rule change) also gets a finding in
  `docs/findings.toml`: what was tried, the result, the outcome (worked / failed / mixed /
  caught) and a one-line gist. Then `make site` regenerates `docs/findings.md` and the site
  data; the tests fail while they are stale. The findings are the "what worked, what did not"
  view of the journey; the journal stays the full narrative.
- A decision with real alternatives gets a record in `docs/decisions/` (never edited once
  accepted; superseded by a new record).
- Link entries to evidence: commit hashes, report paths, ledger trial ids.

## Reviewers

Before declaring a module done, run the `quant-reviewer` agent on it. Before any release, run
the `release-auditor` agent.
Every commit that stages code passes the review gate first: a self-critique and three review
rounds recorded for that exact staged diff (`self-review` skill; enforced by `.githooks/pre-commit`).
