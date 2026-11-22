"use client";
/* Motion: the left scroll ruler, mounted once in the root layout. Styles in app/motion.css. */
import { useEffect } from "react";
import { mountRuler } from "@/lib/motion";

/** Mount the left scroll ruler once. Renders nothing itself. */
export function ScrollRuler() {
  useEffect(() => mountRuler(), []);
  return null;
}
