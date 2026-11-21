"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

// Technical pages link back to the notebook index; the index itself does not.
export function BackLink() {
  const p = usePathname().replace(/\/$/, "");
  return p === "/notebook" ? null : <Link className="small" href="/notebook/">← Lab Notebook</Link>;
}
