import { site } from "@/lib/data";
import { JournalView } from "@/components/interactive";

export const metadata = { title: "Journal" };

export default function Journal() {
  return <JournalView entries={site().journal} />;
}
