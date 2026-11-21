import { BackLink } from "@/components/BackLink";

export default function NotebookLayout({ children }: { children: React.ReactNode }) {
  return <><BackLink />{children}</>;
}
