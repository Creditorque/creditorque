"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

export function Nav() {
  // The brand link in the header goes home, so the menu holds only the places to go from there.
  const path = usePathname();
  return (
    <nav id="nav">
      <Link href="/flywheel/" className={path.startsWith("/flywheel") ? "on" : ""}>How it works</Link>
      <Link href="/notebook/" className={path.startsWith("/notebook") ? "on" : ""}>Lab Notebook</Link>
      <Link href="/context/" className={path.startsWith("/context") ? "on" : ""}>Context Layer</Link>
    </nav>
  );
}
