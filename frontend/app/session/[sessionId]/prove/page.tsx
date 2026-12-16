"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Banner } from "@/components/ui/Banner";
import { Button, LinkButton } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { ErrorState } from "@/components/ui/ErrorState";
import { PageShell } from "@/components/ui/PageShell";
import { Spinner } from "@/components/ui/Spinner";
import { QuestionFlow } from "@/components/measure/QuestionFlow";
import { errorMessage } from "@/lib/api/client";
import { measureApi, type SessionState } from "@/lib/api/measure";

type Stage =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "intro"; session: SessionState }
  | { kind: "running" };

export default function ProvePage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const [stage, setStage] = useState<Stage>({ kind: "loading" });
  const [starting, setStarting] = useState(false);
  const [startError, setStartError] = useState<string | null>(null);

  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let cancelled = false;
    measureApi.session(sessionId).then(
      (session) => {
        // Already started (e.g. page reload): go straight to the questions.
        if (!cancelled) setStage(session.phase === "prove" ? { kind: "running" } : { kind: "intro", session });
      },
      (e) => {
        if (!cancelled) setStage({ kind: "error", message: errorMessage(e) });
      },
    );
    return () => {
      cancelled = true;
    };
  }, [sessionId, reloadKey]);

  async function begin() {
    setStarting(true);
    setStartError(null);
    try {
      await measureApi.startPhase(sessionId, "prove");
      setStage({ kind: "running" });
    } catch (e) {
      setStartError(errorMessage(e));
    } finally {
      setStarting(false);
    }
  }

  return (
    <PageShell title="PROVE IT" description="Show what you can do on your own, with fresh questions.">
      <Banner tone="warning" title="Closed-book mode">
        No notes, no AI, no textbook. Rate how sure you are before each answer. Your results appear after the
        whole check.
      </Banner>

      {stage.kind === "loading" && (
        <div className="flex items-center gap-3 text-muted">
          <Spinner label="Loading" /> Loading…
        </div>
      )}
      {stage.kind === "error" && (
        <ErrorState
          message={stage.message}
          onRetry={() => {
            setStage({ kind: "loading" });
            setReloadKey((k) => k + 1);
          }}
        />
      )}
      {stage.kind === "intro" && (
        <Card title="Ready when you are">
          <ul className="list-disc space-y-1 pl-5">
            <li>
              Topics: {stage.session.concepts.map((c) => c.name).join(", ")}.
            </li>
            <li>The questions are new: different numbers and forms from your practice.</li>
            <li>Once you start, you can&apos;t go back to practice.</li>
          </ul>
          <p role="alert" className="mt-3 min-h-6 font-medium text-gap-fg">
            {startError ?? ""}
          </p>
          <Button size="lg" className="mt-2" onClick={begin} loading={starting}>
            Start PROVE IT
          </Button>
        </Card>
      )}
      {stage.kind === "running" && (
        <QuestionFlow
          sessionId={sessionId}
          phase="prove"
          done={
            <Card title="Check complete" description="Every answer is saved. See how you did on your own.">
              <LinkButton href={`/session/${sessionId}/results`} size="lg">
                See my results
              </LinkButton>
            </Card>
          }
        />
      )}
    </PageShell>
  );
}
