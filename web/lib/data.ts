// Server-only: reads the exported report data at build time. Nothing here computes a statistic;
// every number shown on the site is read from web/data/site.json, written by `make site`.
import { readFileSync } from "node:fs";
import path from "node:path";

/* eslint-disable @typescript-eslint/no-explicit-any */
export type Finding = {
  id: string; date: string; area: string; title: string; tried: string; result: string;
  outcome: string; gist: string; evidence: string[];
};
export type Trial = {
  trial_id: string; module: string; verdict: string; hypothesis: string; reasons: string[];
  bias_checks: { name: string; status: string; reason: string }[];
  equity_curve: { dates: string[]; values: number[] } | null;
  metrics: Record<string, any>; params: Record<string, any>;
  git_commit: string; git_dirty: boolean; reported_at: string; report: string;
};
export type Entry = { date: string; title: string; tags: string[]; html: string };
export type Decision = { id: string; title: string; status: string; html: string };
export type Module = {
  id: string; name: string; milestone: string; status: string; summary: string;
  reproduce?: string; verdicts?: Record<string, number>;
};
export type Site = {
  built_at: string; git_commit: string;
  modules: Module[]; findings: Finding[]; trials: Trial[]; journal: Entry[]; decisions: Decision[];
  outcomes: Record<string, string>; finding_counts: Record<string, number>;
  verdict_counts: Record<string, number>;
  p1: any; p2_demo: any; p3: any; p4: any; p5: any; capability: any; flywheel: any;
};

let cache: Site | null = null;
export function site(): Site {
  cache ??= JSON.parse(readFileSync(path.join(process.cwd(), "data/site.json"), "utf8")) as Site;
  return cache;
}
