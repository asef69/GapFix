import { PageShell } from "@/components/ui/PageShell";
import { EmptyState } from "@/components/ui/ErrorState";

export default function ResultsPage() {
  return (
    <PageShell
      title="Your independent score"
      description="How you did on your own, and how that compares with how sure you felt."
    >
      <EmptyState title="Results are coming on Day 3" />
    </PageShell>
  );
}
