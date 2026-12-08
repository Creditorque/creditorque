import { site } from "@/lib/data";
import { JourneyView } from "@/components/interactive";

export const metadata = { title: "What worked, what did not" };

export default function Journey() {
  const S = site();
  return <JourneyView findings={S.findings} outcomes={S.outcomes} />;
}
