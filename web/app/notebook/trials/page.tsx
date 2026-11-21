import { site } from "@/lib/data";
import { TrialsView } from "@/components/interactive";

export const metadata = { title: "Trials · Credit Research Lab" };

export default function Trials() {
  return <TrialsView trials={site().trials} />;
}
