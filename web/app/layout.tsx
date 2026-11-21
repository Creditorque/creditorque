import type { Metadata, Viewport } from "next";
import Link from "next/link";
import { Nav } from "@/components/Nav";
import { LegacyHashRedirect } from "@/components/LegacyHashRedirect";
import { site } from "@/lib/data";
import "./globals.css";

export const metadata: Metadata = {
  title: "Credit Research Lab",
  description: "Agents do the reading and the testing. People make the calls.",
  robots: { index: false, follow: false },
};
export const viewport: Viewport = { width: "device-width", initialScale: 1, viewportFit: "cover" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  const S = site();
  return (
    <html lang="en">
      <body>
        <LegacyHashRedirect />
        <header className="top">
          <div className="top-in">
            <Link className="brand" href="/">Credit Research Lab</Link>
            <Nav />
          </div>
        </header>
        <main>{children}</main>
        <footer id="foot">
          Built {S.built_at} on top of commit <span className="mono">{S.git_commit}</span>. Every
          number on this site is read from a committed report file; the site computes nothing.
        </footer>
      </body>
    </html>
  );
}
