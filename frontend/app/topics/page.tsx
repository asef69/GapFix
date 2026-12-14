import { PageShell } from "@/components/ui/PageShell";
import { EmptyState } from "@/components/ui/ErrorState";

export default function TopicsPage() {
  return (
    <PageShell
      title="Choose your topics"
      description="Pick the algebra topics you want to practise and prove."
    >
      <EmptyState
        title="Topic selection is coming on Day 2"
        message="This page will list the concepts from the backend."
      />
    </PageShell>
  );
}
