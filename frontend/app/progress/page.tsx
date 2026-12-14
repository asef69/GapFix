import { PageShell } from "@/components/ui/PageShell";
import { EmptyState } from "@/components/ui/ErrorState";

export default function ProgressPage() {
  return (
    <PageShell
      title="Your progress"
      description="Before and after, topic by topic."
    >
      <EmptyState title="Progress is coming on Day 3" />
    </PageShell>
  );
}
