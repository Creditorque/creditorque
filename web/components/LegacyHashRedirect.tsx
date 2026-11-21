"use client";
import { useEffect } from "react";
import { useRouter } from "next/navigation";

// The earlier single-page site used hash routes (#p3, #cap-firewall, ...). Links shared before
// the move keep working: a known hash on the home page is replaced by its new path.
const LEGACY: Record<string, string> = {
  overview: "/", notebook: "/notebook/",
  journey: "/notebook/journey/", trials: "/notebook/trials/", journal: "/notebook/journal/",
  decisions: "/notebook/decisions/", p1: "/notebook/p1/", p2: "/notebook/p2/",
  p3: "/notebook/p3/", p4: "/notebook/p4/",
  "cap-studio": "/capabilities/studio/", "cap-knowledge": "/capabilities/knowledge/",
  "cap-signals": "/capabilities/signals/", "cap-credit": "/capabilities/credit/",
  "cap-data": "/", "cap-radar": "/capabilities/signals/", "cap-forge": "/capabilities/credit/",
  "cap-firewall": "/capabilities/studio/", "cap-autopilot": "/capabilities/studio/",
};

export function LegacyHashRedirect() {
  const router = useRouter();
  useEffect(() => {
    const to = LEGACY[window.location.hash.slice(1)];
    if (to && window.location.pathname === "/") router.replace(to);
  }, [router]);
  return null;
}
