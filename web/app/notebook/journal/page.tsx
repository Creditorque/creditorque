import { site } from "@/lib/data";
import { JournalView } from "@/components/interactive";

export const metadata = { title: "Journal · Credit Research Lab" };

export default function Journal() {
  return <JournalView entries={site().journal} />;
}
