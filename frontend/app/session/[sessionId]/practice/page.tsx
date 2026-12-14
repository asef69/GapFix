import { Banner } from "@/components/ui/Banner";
import { PageShell } from "@/components/ui/PageShell";
import { EmptyState } from "@/components/ui/ErrorState";
import { HelpSlot } from "@/components/measure/HelpSlot";

export default function PracticePage() {
  return (
    <PageShell
      title="Practice"
      description="Work through these like homework. Use the help your course allows."
    >
      <Banner tone="info" title="Check your course rules">
        Use only the help your course permits. The next step is a closed-book
        check, so use this time to learn.
      </Banner>
      <EmptyState title="Practice questions are coming on Day 2" />
      <HelpSlot questionId="placeholder" conceptId="placeholder" attempted={false} />
    </PageShell>
  );
}
