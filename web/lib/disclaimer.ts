// The notice shown with every result (ADR-0053): the site footer, the slides page, every slide's
// footer and the disclaimer slide. One source, so the wording cannot drift between them.
export const NOTICE_SHORT = "Research prototype · results from a simulated market · not investment advice";

// Where the code lives: the public repository (the title slide and the evidence slide show it;
// null hides it).
export const REPO: string | null = "https://github.com/Creditorque/creditorque";

// The author named on the title slide.
export const AUTHOR = "August Sun";

export const NOTICE: [string, string][] = [
  ["A personal learning project",
    "One independent attempt to build what a credit research team could use, based on a personal understanding of credit research and made for learning and discussion. It is not affiliated with, sponsored or endorsed by any firm, and the views in it are the author's own."],
  ["An end-to-end prototype",
    "CrediTorque is a research prototype of the whole loop, from what a credit team knows to trades and their outcomes. It is not a production system and manages no money."],
  ["A simulated market",
    "The flywheel results come from a simulated credit market whose causes of downgrades are planted and known; its portfolio manager and agents are scripts. A result there shows the machine is built correctly, not that a strategy works on real bonds."],
  ["Public data only",
    "The modules tested on real data use public sources only (SEC EDGAR, FRED, public prices). No proprietary or client data is used."],
  ["Not investment advice",
    "Nothing here is investment advice, an offer, or a recommendation to buy or sell any security. Results on simulated or historical data do not indicate future performance."],
  ["Reproducible",
    "Every figure is read from committed reports and can be reproduced from the code at the commit shown in the site footer."],
  ["Provided as is",
    "The code, the site and the slides are provided as is, without warranty of any kind. Much of the code was written with an AI coding assistant and is guarded by automated checks; errors remain possible."],
];

// One sentence for the site footer.
export const NOTICE_FOOT =
  "CrediTorque is an end-to-end research prototype. The flywheel results come from a simulated credit market; nothing on this site is investment advice or an offer to buy or sell any security.";
