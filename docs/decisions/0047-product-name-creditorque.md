# 0047 — The product is renamed CrediTorque, served at creditorque.com; the menu is grouped

Status: accepted    Date: 20261208T0117    Supersedes in part: ADR-0046 (the site's name and
domain); design 07 §7.2 (the two-item menu) and §7.3 (the name)

## Context
The site was named Crediverse, for "credit universe". The owner wanted a name that says what the
platform is for (AI work for a credit investment team, with the flywheel at its core) and a
domain that could be bought. The menu had grown to three flat links while the site had grown to
about twenty pages, so a reader could not see from the header where a page sits.

What is fundamentally true:
- A name is read before anything else on the page. "Universe" says breadth; the platform's claim
  is a loop that turns research into positions and its results back into research.
- A flat menu of three links hides the capability pages and the notebook's sections; a reader
  finds them only by opening the index pages.

## Options
1. **Name.** (a) Keep Crediverse. (b) A name built on the loop: CrediTorque (torque is what turns
   a flywheel), among others the owner was shown. (c) A plain descriptive name.
2. **Menu.** (a) Keep three flat links. (b) Four items grouped as a reader meets the work, each
   with a panel naming its pages and a one-line note; one sheet on a phone. (c) A sidebar.

## Decision
1b and 2b. The owner chose CrediTorque and bought creditorque.com. `BRAND.name` is CrediTorque;
the mark is an open ring that reads as a C and as a clockwise arrow turning around a hub, and the
same drawing is the site's icon. The menu has Platform, Flywheel, Context Layer (marked Live) and
Lab Notebook, as design 07 §7.2 now describes. A sidebar was rejected: most pages are long reading
pages and a sidebar narrows them.

Records written before this date keep the old name; they are not edited.

## Results
In a browser on the development server: every panel opens on hover and on click and closes on
Escape and a click outside; at 390 px wide the sheet lists every page with no horizontal scroll,
in both themes. The static build passes, writes `icon.svg`, and titles pages "… · CrediTorque".

## Consequences
- The service must list every origin the site is served from (`CONTEXT_ALLOWED_ORIGIN`): when the
  domain was added without it, the Context Layer page showed no graphs.
- The Vercel project names and the README still say Crediverse; renaming them is a later step.
- Revisit 2b if the site grows past about thirty pages (then a search box earns its place).
