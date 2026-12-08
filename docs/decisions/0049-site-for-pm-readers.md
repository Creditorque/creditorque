# 0049 — The site is rewritten for PMs and AI team leads: one story, three menu items, an appendix

Status: accepted    Date: 20261208T0150    Supersedes in part: ADR-0047 (the four-item menu);
design 07 §7.3 (the home page as the architecture)

## Context
The site's readers are PMs and AI team leads. The owner found the menu repetitive and the
flywheel material too long: the five-stage story was told on the home page, on `/flywheel/`, on
the notebook index and again on each capability page. The home page ran to about 1,700 words with
three architecture diagrams; one capability page ran to about 1,700 words; the detailed flywheel
page and the acceptance page run to several thousand words each.

What is fundamentally true:
- A PM or a team lead decides in a few minutes whether the work matters to them. They need what
  it does for a PM, how the loop works, the proof and its limits; every component and every trial
  is for the few who then want to check.
- An idea told in four places costs the reader four reads and drifts out of step in four files.
- The full record has value as evidence and must stay reachable; hiding it would look like hiding
  failures.

## Options
1. **Structure.** (a) Keep the four menu items and shorten the text. (b) Three items, each idea told
   once: Capabilities, Context Layer, Evidence; the long pages in an appendix linked from the
   footer and the Evidence menu. (c) A flat menu of five links with no panels.
2. **Old addresses.** (a) Move pages under new paths with redirect stubs. (b) Keep every page at
   its address and change only where it is listed and how it is labelled.
3. **Long material on a capability page.** (a) Move it to the appendix. (b) Keep it on the page,
   collapsed under "More detail".

## Decision
1b (the owner's choice among the three), 2b, 3b. The home page has the three things a PM gets,
the loop in five one-line steps, four counts from the simulated market with what they do not
show, and a pointer to the live Context Layer. Each capability page shows what the PM gets, its
status, two numbers that check it, its main built risks with their control and its honest
limit; the rest is collapsed. Evidence lists the prototype results (the old `/flywheel/`,
shortened), the module results (the old notebook index, reduced to one row per step) and what
worked and what did not. The appendix lists the loop step by step, the acceptance tests, trials,
decisions, journal, progress, the record counts and the reproduce commands. Every page keeps its
address (2b), so no link breaks and no redirect page is needed; static export has no server
redirects, and a stub would flash an empty page. A collapsed section (3b) keeps a capability's
diagrams next to the capability they explain.

No number changed: every page reads the same report data as before.

## Results
Visible words in the main column, before and after (collapsed text not counted): home 1,701 to
351; Knowledge Engine 1,682 to 245; Signal Forge 559 to 203; Agent Studio 867 to 243; Systematic
Credit 1,158 to 210; prototype results 1,092 to about 460 of prose (909 with chart labels and
the rules table); module results 413 to 259. At 390 px no page scrolls sideways, in both
themes; the menu sheet lists every page. Site tests pass and the static build passes.

## Consequences
- A reader who wants the architecture diagrams opens a capability's "More detail".
- The Evidence pages and the appendix are where numbers are checked; the home page carries only
  four counts.
- Revisit if readers ask for the architecture on the first page (a design review), or if the
  Evidence menu grows past five items.
