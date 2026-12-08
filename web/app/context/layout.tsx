import type { Metadata } from "next";
import "./context.css";

// A working prototype: anyone may read and search it; adding needs the passcode (design 09).
export const metadata: Metadata = {
  title: "Context Engine",
  description: "A temporal knowledge graph of issuers, bonds, lenders, holders and ratings, built from dated texts.",
};

export default function ContextLayout({ children }: { children: React.ReactNode }) {
  return <div className="cx">{children}</div>;
}
