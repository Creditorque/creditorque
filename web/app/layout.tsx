import type { Metadata, Viewport } from "next";
import { Analytics } from "@vercel/analytics/next";
import Link from "next/link";
import { Nav } from "@/components/Nav";
import { LegacyHashRedirect } from "@/components/LegacyHashRedirect";
import { site } from "@/lib/data";
import { BRAND } from "@/lib/brand";
import { Mark, Wordmark } from "@/components/Mark";
import { ScrollRuler } from "@/components/motion";
import { NOTICE_FOOT } from "@/lib/disclaimer";
import "./globals.css";
import "./motion.css";

export const metadata: Metadata = {
  title: { default: BRAND.name, template: `%s · ${BRAND.name}` },
  description: BRAND.tagline,
  robots: { index: false, follow: false },
  // The link preview a chat app or social site shows when the URL is shared (scripts/share_card.py).
  metadataBase: new URL("https://www.creditorque.com"),
  openGraph: {
    type: "website",
    siteName: BRAND.name,
    title: BRAND.name,
    description: BRAND.tagline,
    images: [{ url: "/og.png", width: 1200, height: 630, alt: `${BRAND.name}: ${BRAND.tagline}` }],
  },
  twitter: { card: "summary_large_image", images: ["/og.png"] },
};
export const viewport: Viewport = { width: "device-width", initialScale: 1, viewportFit: "cover" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  const S = site();
  return (
    <html lang="en">
      <body>
        <LegacyHashRedirect />
        <ScrollRuler />
        <header className="top">
          <div className="top-in">
            <Link className="brand" href="/" aria-label={`${BRAND.name}, home`}><Mark /><Wordmark /></Link>
            <Nav />
          </div>
        </header>
        <main>{children}</main>
        <footer id="foot">
          <nav aria-label="More">
            <Link href="/flywheel/">Prototype results</Link>
            <Link href="/notebook/">Module results</Link>
            <Link href="/appendix/">Appendix: full detail and the record of the build</Link>
          </nav>
          Built {S.built_at} on top of commit <span className="mono">{S.git_commit}</span>. Every
          number on the report pages is read from a committed report file; those pages compute
          nothing. The Context Engine page is the exception: it reads a live graph from its own service.
          <p className="foot-notice"><b>Important notice.</b> {NOTICE_FOOT}</p>
          <p className="foot-notice">Page views are counted by Vercel Web Analytics, which sets no cookies.</p>
        </footer>
        <Analytics />
      </body>
    </html>
  );
}
