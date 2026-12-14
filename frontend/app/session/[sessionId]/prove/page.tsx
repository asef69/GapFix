import { Banner } from "@/components/ui/Banner";
import { PageShell } from "@/components/ui/PageShell";
import { EmptyState } from "@/components/ui/ErrorState";

export default function ProvePage() {
  return (
    <PageShell
      title="PROVE IT"
      description="Show what you can do on your own, with fresh questions."
    >
      <Banner tone="warning" title="Closed-book mode">
        No notes, no AI, no textbook. Rate how sure you are before each answer.
        Your results appear after the whole check.
      </Banner>
      <EmptyState title="PROVE IT questions are coming on Day 2" />
    </PageShell>
  );
}
