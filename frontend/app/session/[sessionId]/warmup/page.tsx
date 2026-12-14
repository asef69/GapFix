import { PageShell } from "@/components/ui/PageShell";
import { EmptyState } from "@/components/ui/ErrorState";

export default function WarmupPage() {
  return (
    <PageShell
      title="Warm-up"
      description="A few quick questions to get started."
    >
      <EmptyState title="Warm-up questions are coming on Day 2" />
    </PageShell>
  );
}
