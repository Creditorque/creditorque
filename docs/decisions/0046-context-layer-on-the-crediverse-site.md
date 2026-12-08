# 0046 — The Context Layer page moves to the Crediverse site; anyone may read, the passcode adds

Status: accepted    Date: 20261207T2345    Supersedes in part: ADR-0045 (where the page lives,
and the passcode on every route)

## Context
ADR-0045 put the Context Layer's page on another site, at an address out of its menu, with the
passcode needed for every route, reads included. The owner has since decided that the platform's
pages (the flywheel, the notebook and now the Context Layer) belong on one site of their own,
the Crediverse site in `web/`, served at its own domain, and that the Context Layer should be
open to read.

What is fundamentally true:
- A reader who has to ask for a passcode before seeing anything does not see the work. The graph
  holds only what was pasted into it; the risk the passcode guards is spending, not secrecy.
- What spends the owner's money is extraction: each added text makes several model calls. A
  search spends one embedding call; a read spends nothing.
- Design 07 says the Crediverse site computes nothing and has no backend: every number it shows
  is in a committed report file. A page that reads a live graph cannot meet that rule.

## Options
1. **Where the page lives.** (a) Stay on the other site, as ADR-0045 had it. (b) A page in the
   Crediverse site (`web/app/context/`), calling the same service. (c) A site of its own.
2. **Who may read.** (a) The passcode for everything, as before. (b) Anyone may read and search;
   the passcode is needed to create a graph or add a text. (c) Anyone may read; search also needs
   the passcode.
3. **Design 07's rule that the site computes nothing.** (a) Keep it, and keep the Context Layer
   off the site. (b) Keep it for every report page and name the Context Layer page as the one
   exception, said on the page's footer.

## Decision
1b, 2b, 3b. The page moves into `web/` at `/context/` and is listed in its menu; it is built into
the static export like every other page and calls the service, whose address is baked in at
build time (`NEXT_PUBLIC_CONTEXT_API`). Reading (graphs, the view, neighbours, the timeline, one
text) and searching need no passcode. Creating a graph and adding a text need it; the page asks
for it only when one of those is chosen, checks it with `GET /api/unlock` (which writes nothing),
and keeps it in the tab. Searches stay capped by the daily search limit (default 1,000), so an
open search spends at most that many embedding calls a day. The service accepts a list of origins
so the site's development server and its deployed domain can both call it.

The report pages keep design 07's rule unchanged. The Context Layer page is the one exception:
it computes nothing itself either, but what it shows is read from a live service, not from a
committed file, and the footer says so.

The other site's page is not merged or published; its branch stays where it is.

## Results
The service's 33 tests pass with the new rule: reads open, every write and `unlock` refused
without the passcode or with a wrong one, two origins allowed and a third refused. In a browser
against the local service: the page opened with no passcode and drew 300 of 622 entities of the
simulated bond market; "New graph" asked for the passcode, refused a wrong one, accepted the right
one and then showed the form; both themes drawn from the site's colours. The site's static build
includes `/context/`.

## Consequences
- Anyone with the link can read every graph in the store. Only text that may be public belongs
  in it; this was already true of the hosted store's free tier (no TLS, ADR-0045).
- An open search can be spent by anyone up to the daily cap; raise or lower
  `CONTEXT_DAILY_SEARCHES` if that becomes a cost.
- The site is no longer purely static in what it shows; a reader who wants to reproduce a number
  on the Context Layer page has the service and its texts, not a report file.
- Deployment: the site at its own domain and the service at a subdomain, each a Vercel project;
  `CONTEXT_ALLOWED_ORIGIN` names the site's origin.
- Revisit 2b if the graphs must hold text that is not public (then reads need accounts), or if
  open searches approach the cap.
