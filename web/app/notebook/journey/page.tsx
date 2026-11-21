import { site } from "@/lib/data";
import { JourneyView } from "@/components/interactive";

export const metadata = { title: "Journey · Credit Research Lab" };

export default function Journey() {
  const S = site();
  return <JourneyView findings={S.findings} outcomes={S.outcomes} />;
}
