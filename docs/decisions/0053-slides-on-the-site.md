# 0053 — The slides are a page of the site, with a PDF printed from it

Status: accepted    Date: 20261209T0607

## Context
The owner asked for slides that condense what CrediTorque does, readable as a web page and
downloadable as a PDF, for leadership, PMs and quant researchers, with technical detail for the
quant, AI and engineering teams in a second part.

What is fundamentally true:
- A deck states numbers. A number typed into a slide tool goes stale the day the data changes;
  the site already reads every count from one file.
- A slide is read at a fixed aspect ratio on a projector or a page, and as a scroll on a phone.
- Two copies of the same lesson text drift apart.

## Options
1. Where it lives: (a) a slide file made in a presentation tool; (b) a separate page outside the
   repo; (c) a page of the site at `/deck/`.
2. The PDF: (a) a print button for the reader; (b) printed once by headless Chrome and served as a
   static file.
3. The slide format: (a) a slide library; (b) plain sections, 16:9, sizes in em of a font that
   follows the slide's width.

## Decision
1c: a title slide (name, website, code link once the repository is public) and a disclaimer
slide, then thirteen slides (one-slide overview, summary, problem, loop, readers, capabilities, referee, costs, proof,
evidence takes time, lessons, scope of the evidence, next step) and a technical appendix of nine (point in time, the referee's statistics, costs, the Context Engine,
language models, the Agent Studio, the simulated market, engineering checks, where the evidence
is). Counts come from `site.json`; a pass claim shows only while every acceptance condition holds;
other numbers cite their findings, and an unknown finding id fails the build. Lesson text moves
to `web/lib/lessons.ts`, shared with `/lessons/`.

2b: `make deck` builds the site, prints `/deck/` to `web/public/creditorque-deck.pdf` (one
1280 x 720 page per slide, from the page's `@page` rule) and builds again. The PDF is committed,
since the host serves files and does not run Chrome. 2a was rejected: a reader's print dialog
gives a different result in every browser.

3b: no library. Present mode shows one slide full screen (arrows, space, click; Escape leaves).
Slides are always light, as they are printed and projected. On a phone they become cards of
normal text.

4. An important notice, from one source (`web/lib/disclaimer.ts`): the whole notice above the
   deck and on the second slide (a personal learning project, not affiliated with or endorsed by
   any firm; an end-to-end prototype; a simulated market with planted causes and scripted PM and
   agents; public data only; not investment advice; reproducible; provided as is, much of the
   code written with an AI coding assistant), one line in every slide's footer and on the title
   slide, and one sentence in the footer of every site page. A
   reader who sees one slide, a printed page or any site page sees what the results are not.

5. Slides is a top-level menu item, a plain link beside Context Engine: the deck is the
   shortest complete account of the platform, so it should be one click from any page.

6. Every slide title states the slide's conclusion as a sentence ("the referee passed 1 of 56
   strategies on public data"), not its topic ("Discipline"), so the titles read alone are the
   summary; a title that states a count reads it from the data, and the pass claim keeps its
   condition. A chart is added where the claim is a comparison or a count a reader should see:
   one square per referee trial, gross against net Sharpe ratio per factor variant, twenty
   simulated markets as twenty dots against the bar set before the run, the smallest p-value an
   exact test can reach by number of time periods, and before and after bars for break-even
   entry. Charts are plain HTML and SVG (no library), carry their numbers as text, and use the
   site's status colours; a categorical palette check passed, with labels on the one colour below
   3:1 contrast.
   Titles say what AI does in the team's day (language models file facts, agents propose ideas,
   code referees them) without claiming more than was run: the simulated loop's agents are
   scripts, so those titles name the loop agents plug into. The loop slide reuses the home page's flywheel
   ring (`web/components/Flywheel.tsx`), so the site and the deck draw the loop the same way.

## Consequences
- The PDF can fall behind the data; rerun `make deck` when the data changes. The page itself is
  always current.
- The root ignore rule for PDFs is overridden for this one file in `web/.gitignore`.
- Revisit 3b if slides need animation or speaker notes.
