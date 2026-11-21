"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

export function Nav() {
  const inNotebook = usePathname().startsWith("/notebook");
  return (
    <nav id="nav">
      <Link href="/" className={inNotebook ? "" : "on"}>Capabilities</Link>
      <Link href="/notebook/" className={inNotebook ? "on" : ""}>Lab Notebook</Link>
    </nav>
  );
}
