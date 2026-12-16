"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { Banner } from "@/components/ui/Banner";
import { LinkButton } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { PageShell } from "@/components/ui/PageShell";
import { HelpSlot } from "@/components/measure/HelpSlot";
import { QuestionFlow } from "@/components/measure/QuestionFlow";

export default function PracticePage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const prove = `/session/${sessionId}/prove`;

  return (
    <PageShell
      title="Practice"
      description="Work through these like homework. Use the help your course allows."
    >
      <Banner tone="info" title="Check your course rules">
        Use only the help your course permits. The next step is a closed-book check, so use this time to learn.
      </Banner>
      <p>
        <Link href={prove} className="text-primary underline">
          Skip practice and go to PROVE IT
        </Link>
      </p>
      <QuestionFlow
        sessionId={sessionId}
        phase="practice"
        aside={(q, attempted) => (
          <HelpSlot questionId={q.question_id} conceptId={q.concept_id} attempted={attempted} />
        )}
        done={
          <Card
            title="Practice done"
            description="Now show what you can do on your own: fresh questions, closed-book."
          >
            <LinkButton href={prove} size="lg">
              Go to PROVE IT
            </LinkButton>
          </Card>
        }
      />
    </PageShell>
  );
}
