import { ContextLab } from "@/components/context/ContextLab";

// The backend is a separate service (context_layer/ in this repository); this page only calls it.
// NEXT_PUBLIC_CONTEXT_API is read at build time: the static export bakes it in.
export default function ContextPage() {
  return <ContextLab api={process.env.NEXT_PUBLIC_CONTEXT_API ?? "http://localhost:8787"} />;
}
