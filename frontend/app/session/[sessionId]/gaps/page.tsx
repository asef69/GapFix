import { PageShell } from "@/components/ui/PageShell";
import { EmptyState } from "@/components/ui/ErrorState";

export default function GapsPage() {
  return (
    <PageShell
      title="Your gap map"
      description="Which topics are cleared, and which need reinforcement."
    >
      <EmptyState title="The gap map is coming on Day 3" />
    </PageShell>
  );
}
