# 0052 — One name for capability 1: the Context Engine, with a fact graph and decision memory

Status: accepted    Date: 20261208T1211

## Context
The same concept had four names on the site and in the docs: Knowledge Engine (capability 1),
Context Layer (the live graph), knowledge layer and context graph (its two stores). A reader
could not tell whether these were four things or one. The live page also used terms (episode,
fact, valid time) and code names for simulated entities with no explanation.

What is fundamentally true:
- One concept with several names reads as several concepts.
- Renaming code, paths and committed records costs broken links and rewritten history for no
  gain to a reader; names a reader sees are what matter.
- A term explained where it is used is read; a glossary on another page is rarely opened.

## Options
1. (a) Keep Knowledge Engine for the capability and Context Layer for the service. (b) One name,
   Context Engine, for both, with its two stores named fact graph and decision memory.
2. Code and records: (a) rename the package, path and capability id too. (b) Keep them.
3. Unfamiliar terms on the live page: (a) a glossary link. (b) A tooltip beside each term, a
   coloured tag per kind, and a key saying that names are codes.

## Decision
1b, 2b, 3b. Reader-facing text in the site, READMEs and live design docs says Context Engine,
fact graph and decision memory. The `context_layer` package, the `/context/` path, the
`knowledge` capability id, committed decision records and journal entries keep their wording.
The live page gains tooltips (`Tip`), coloured kind tags (`KindTag`), a "Names are codes" key,
and Live and Ended status tags in the status colours.

## Consequences
- New reader-facing text uses the three names; older records keep theirs and are read as
  history.
- Code names and reader names now differ for one capability; design 09 states the mapping.
