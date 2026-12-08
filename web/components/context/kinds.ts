// What the graph is coloured by. Entities carry a type label set at extraction (the backend's
// context_layer/kinds.py); facts carry a free-form name such as DOWNGRADED_RATING_OF, sorted
// here into five groups by the words in it. Each fact group shares a colour with the entity
// type it is most about, so rating facts and rating agencies read as one family.

export type Kind = { key: string; label: string; color: string };

const KINDS = ["company", "debt", "rating", "firm", "person", "other"] as const;
export type Hue = (typeof KINDS)[number];

const NODE: Record<string, { hue: Hue; label: string }> = {
  Company: { hue: "company", label: "Company" },
  DebtInstrument: { hue: "debt", label: "Debt" },
  RatingAgency: { hue: "rating", label: "Rating agency" },
  FinancialFirm: { hue: "firm", label: "Bank, investor, adviser" },
  Person: { hue: "person", label: "Person" },
};

// First match wins, so a name that mentions both a rating and a note counts as a rating fact.
const EDGE: { hue: Hue; label: string; words: RegExp }[] = [
  { hue: "rating", label: "Rating", words: /RATING|RATED|RATES|DOWNGRAD|UPGRAD|OUTLOOK|REVIEW|WATCH/ },
  { hue: "debt", label: "Debt and financing", words: /LOAN|NOTE|BOND|DEBT|COVENANT|EXCHANGE|ISSUE|REDEEM|REFINANC|LEVERAGE|BORROW|LEND|DEFAULT|MATUR|COUPON|FACILITY|ARRANG|UNDERWR|RESTRUCTUR|FINANCING/ },
  { hue: "firm", label: "Ownership and deals", words: /ACQUIR|INVEST|BUY|BOUGHT|HOLD|(^|_)OWN(S|ED|ER)?(_|$)|STAKE|EQUITY|PURCHAS|MERG|SELL|SOLD|FUND|SPONSOR/ },
  { hue: "person", label: "People and roles", words: /CHIEF|CEO|CFO|EXECUTIVE|DIRECTOR|OFFICER|WORK|EMPLOY|APPOINT|STEPPED|RESIGN|HIRE|ADVIS|PRESIDENT|CHAIR|FOUNDER/ },
  { hue: "company", label: "Customers and contracts", words: /CUSTOMER|SUPPL|CONTRACT|BUSINESS|REVENUE|SALES|AGREEMENT|CLIENT|PARTNER|COMPET/ },
];

export function palette(el: Element): Record<Hue, string> {
  const css = getComputedStyle(el);
  return Object.fromEntries(KINDS.map((k) => [k, css.getPropertyValue(`--cx-${k}`).trim() || "#888"])) as Record<Hue, string>;
}

export function nodeKind(labels: string[]): { key: string; label: string; hue: Hue } {
  const t = labels.find((l) => l in NODE);
  return t ? { key: `node:${t}`, ...NODE[t] } : { key: "node:other", label: "Other", hue: "other" };
}

export function edgeKind(name: string): { key: string; label: string; hue: Hue } {
  const n = name.toUpperCase();
  const k = EDGE.find((e) => e.words.test(n));
  return k ? { key: `edge:${k.hue}`, label: k.label, hue: k.hue } : { key: "edge:other", label: "Other", hue: "other" };
}

/** The legend rows in a fixed order, with how many of each are drawn. */
export function legend(labels: string[][], names: string[]) {
  const count = (keys: string[]) => keys.reduce((m, k) => m.set(k, (m.get(k) ?? 0) + 1), new Map<string, number>());
  const nodes = count(labels.map((l) => nodeKind(l).key));
  const edges = count(names.map((n) => edgeKind(n).key));
  const rows = (
    all: { key: string; label: string; hue: Hue }[],
    seen: Map<string, number>,
  ) => all.filter((k) => seen.has(k.key)).map((k) => ({ ...k, n: seen.get(k.key)! }));
  return {
    nodes: rows([...Object.keys(NODE).map((t) => ({ key: `node:${t}`, ...NODE[t] })), { key: "node:other", label: "Other", hue: "other" }], nodes),
    edges: rows([...EDGE.map((e) => ({ key: `edge:${e.hue}`, label: e.label, hue: e.hue })), { key: "edge:other", label: "Other", hue: "other" }], edges),
  };
}
