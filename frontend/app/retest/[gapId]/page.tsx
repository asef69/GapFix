import { PageShell } from "@/components/ui/PageShell";
import { EmptyState } from "@/components/ui/ErrorState";

export default function RetestPage() {
  return (
    <PageShell
      title="Retest"
      description="Fresh questions on the topic you just reviewed."
    >
      <EmptyState title="Retest is coming on Day 3" />
    </PageShell>
  );
}
