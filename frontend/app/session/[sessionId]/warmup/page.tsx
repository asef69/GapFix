"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { LinkButton } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { PageShell } from "@/components/ui/PageShell";
import { QuestionFlow } from "@/components/measure/QuestionFlow";

export default function WarmupPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const practice = `/session/${sessionId}/practice`;

  return (
    <PageShell title="Warm-up" description="A few quick questions to get started. You'll see right away how you did.">
      <p>
        <Link href={practice} className="text-primary underline">
          Skip the warm-up
        </Link>
      </p>
      <QuestionFlow
        sessionId={sessionId}
        phase="warmup"
        done={
          <Card title="Warm-up done" description="Next, practise these topics like homework.">
            <LinkButton href={practice} size="lg">
              Continue to practice
            </LinkButton>
          </Card>
        }
      />
    </PageShell>
  );
}
