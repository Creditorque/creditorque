# 0051 — Capability pages in three tabs; the home page names three readers and the AI team as the operator; a lessons page split by role

Status: accepted    Date: 20261208T1211    Supersedes in part: ADR-0049 (the capability page's
single "More detail" fold; the home page written for the PM alone)

## Context
After ADR-0049 a capability page was short, but everything past the first screen sat in one
collapsed "More detail": the components, the steps of the prototype stage, the experiments and
every measure and risk. A reader who wanted the experiments had to open the fold and scroll past
the design. The owner also asked for three things: the value stated for quant researchers and
leadership as well as PMs; the AI team, not the PM, shown as the one who runs the loop;
and one page that says what the build taught, split by who acts on it.

What is fundamentally true:
- A capability page answers three different questions: how does it work, what was tried, and
  how is it judged. A reader usually wants one of them at a time.
- A fold hides its content from a reader who does not know it is there; a tab names it.
- A lesson is only as good as the findings behind it. A takeaway with no finding is an opinion,
  and a takeaway citing a finding that was renumbered points at the wrong evidence.
- Leadership, engineering and the AI team act on different levers (funding and judging a pilot;
  data and checks; models, agents and intake), so one list asks each reader to translate.

## Options
1. **Capability page.** (a) Keep one fold. (b) Three tabs, Methodology, Experiments and
   Evaluation, one shown at a time, the open tab in the URL hash. (c) Three separate pages per
   capability.
2. **Who the home page speaks to.** (a) The PM alone. (b) One line each for PMs, quant
   researchers and leadership, with the AI team as the operator.
3. **Lessons.** (a) A section on the journey page. (b) Their own page: lessons for everyone, then
   a tab per role, each takeaway tied to findings by id.

## Decision
1b. The tabs share one component (`web/components/CapTabs.tsx`); a link can open a tab by its
hash; switching from lower on the page returns to the tab's top. Inside Methodology the long
"what it does / how it works" lists stay folded as design detail. 1c was rejected: four
capabilities times three pages, each too short to stand alone.

2b. The PM tells, asks, receives and signs off; the AI team takes in, files and digests
what people know and runs the loop.

3b at `/lessons/`, the first item of Evidence: the outcome counts of every finding, five lessons
for everyone, then tabs for leadership, engineering and the AI team, five takeaways each.
Each takeaway is a claim, what we do about it, and its findings folded beneath with outcome and
gist read from `site.json`; an unknown finding id fails the build.

## Results
In Chrome: each capability page opens on Methodology; `#experiments` and `#evaluation` open
their tabs; the lessons page shows 111 findings (47 worked, 24 mixed, 17 failed, 23 caught), its
tabs and folded evidence. A first draft of the leadership tab said failures outnumbered successes
(40 against 47); rewritten to "more than a third".

## Consequences
- A new section on a capability page goes in one of the three tabs.
- A takeaway must cite findings; renumbering a finding breaks the lessons build on purpose.
- The lessons are written by hand from the findings, so they can fall behind new findings;
  reread them when a finding changes a lesson.
