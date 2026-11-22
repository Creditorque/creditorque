"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

export function Nav() {
  const path = usePathname(), inNotebook = path.startsWith("/notebook"), inDemo = path.startsWith("/flywheel");
  return (
    <nav id="nav">
      <Link href="/" className={inNotebook || inDemo ? "" : "on"}>Capabilities</Link>
      <Link href="/flywheel/" className={inDemo ? "on" : ""}>How it works</Link>
      <Link href="/notebook/" className={inNotebook ? "on" : ""}>Lab Notebook</Link>
    </nav>
  );
}
