"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

// Pages under /notebook/ link back to where they are listed (ADR-0049): a module's results to
// Module results, the record of the build to the Appendix. The index and the journey (an Evidence
// item of its own) have no back link.
const APPENDIX = ["trials", "journal", "decisions", "progress", "flywheel"];

export function BackLink() {
  const page = usePathname().replace(/\/$/, "").split("/")[2] ?? "";
  if (!page || page === "journey") return null;
  return APPENDIX.includes(page)
    ? <Link className="small" href="/appendix/">← Appendix</Link>
    : <Link className="small" href="/notebook/">← Module results</Link>;
}
