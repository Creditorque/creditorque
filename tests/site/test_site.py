"""Site smoke checks (Design 07 §5): exported data is current, pages are not indexable, the
findings register is well formed and its evidence exists. Run `make site` if these fail."""

import json
import re
from pathlib import Path

from site_export import run

ROOT = Path(__file__).resolve().parents[2]
VOLATILE = ("built_at", "git_commit")


def _committed_site() -> dict:
    return json.loads((ROOT / "web/data/site.json").read_text())


def test_exported_data_is_current():
    fresh, old = run.build(ROOT), _committed_site()
    for k in VOLATILE:
        fresh.pop(k), old.pop(k)
    assert json.loads(json.dumps(fresh)) == old, "web/data/site.json is stale: run `make site`"


def test_findings_markdown_is_current():
    expected = run.findings_md(run.load_findings(ROOT))
    assert (ROOT / "docs/findings.md").read_text() == expected, "run `make site`"


def test_findings_evidence_paths_exist():
    for f in run.load_findings(ROOT):
        assert f["gist"] and f["tried"] and f["result"], f["id"]
        for e in f["evidence"]:
            if "/" in e:
                assert (ROOT / e).exists(), f"{f['id']}: missing evidence {e}"


def test_index_json_is_current():
    fresh = run.index_json(run.build(ROOT))
    old = json.loads((ROOT / "reports/index.json").read_text())
    fresh.pop("git_commit"), old.pop("git_commit")
    assert fresh == old, "reports/index.json is stale: run `make site`"


def test_findings_ids_unique_and_dates_well_formed():
    # Findings are listed in the order recorded (as is the journal), not sorted by timestamp.
    found = run.load_findings(ROOT)
    assert len({f["id"] for f in found}) == len(found)
    assert all(re.fullmatch(r"\d{8}T\d{4}", f["date"]) for f in found)


def test_pages_are_noindex():
    # Every page inherits the root layout's metadata, which Next renders as a robots meta tag.
    layout = (ROOT / "web/app/layout.tsx").read_text()
    assert "robots: { index: false, follow: false }" in layout


PREVIEW_BOTS = {
    "Twitterbot",
    "LinkedInBot",
    "Slackbot",
    "Slackbot-LinkExpanding",
    "facebookexternalhit",
    "WhatsApp",
    "Discordbot",
    "TelegramBot",
}


def test_robots_disallows_all_but_link_previews():
    # Groups: consecutive User-agent lines, then their rules. Only link-preview bots may fetch;
    # every other crawler, search engines included, is disallowed everything.
    groups, agents, rules = [], [], []
    for line in (ROOT / "web/public/robots.txt").read_text().splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        key, _, value = (part.strip() for part in line.partition(":"))
        if key == "User-agent":
            if rules:
                groups.append((agents, rules))
                agents, rules = [], []
            agents.append(value)
        else:
            rules.append((key, value))
    groups.append((agents, rules))
    assert (["*"], [("Disallow", "/")]) in groups
    allowed = {a for agents, rules in groups if ("Allow", "/") in rules for a in agents}
    assert allowed <= PREVIEW_BOTS


def test_every_page_route_reads_exported_data_only():
    # The browser computes nothing: pages read web/data/site.json through lib/data.ts, never a
    # report file directly, so every number traces to `make site`.
    for page in (ROOT / "web/app").rglob("*.tsx"):
        text = page.read_text()
        assert "reports/" not in text.replace("<code>reports/", ""), page
        assert "readFileSync" not in text, page


def test_markdown_subset():
    html = run.md_to_html("Para `a<b` **bold** [x](y.md)\n\n- one\n- two\n\n| h |\n|---|\n| c |")
    assert "<code>a&lt;b</code>" in html and "<strong>bold</strong>" in html
    assert "<ul><li>one</li><li>two</li></ul>" in html and "<td>c</td>" in html
    assert "href" not in html  # repository links are not live on the site


def test_signal_trials_export_skill_not_returns():
    """p3 signal reports have no return series: no equity curve, Brier skill and AUC instead."""
    from site_export import run

    sig = [t for t in run.load_trials(ROOT) if t["module"] == "p3"]
    for t in sig:
        assert t["equity_curve"] is None
        assert all(t["metrics"][k] is not None for k in ("bss", "bss_ci", "auc", "n"))
    for t in run.load_trials(ROOT):
        if t["module"] == "p1":
            assert t["equity_curve"]["dates"]


def test_p5_page_reads_the_run_as_written():
    """The p5 export copies the latest run's funnel and rows; its trials join the trial list."""
    from site_export import run

    p5 = run.load_p5(ROOT)
    assert p5 is not None
    f = p5["funnel"]
    assert f["proposed"] == len(p5["rows"]) == f["ledger"]["registered"]
    assert all(r["gross_sharpe_ann"] is not None for r in p5["rows"] if r["verdict"])
    ids = {t["trial_id"] for t in run.load_trials(ROOT) if t["module"] == "p5"}
    assert {r["id"] for r in p5["rows"] if r["verdict"]} <= ids
