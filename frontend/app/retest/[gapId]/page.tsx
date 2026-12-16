"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Banner } from "@/components/ui/Banner";
import { Button, LinkButton } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { ErrorState } from "@/components/ui/ErrorState";
import { PageShell } from "@/components/ui/PageShell";
import { Spinner } from "@/components/ui/Spinner";
import { MasteryBadge } from "@/components/measure/MasteryBadge";
import { QuestionFlow } from "@/components/measure/QuestionFlow";
import { ScoreDelta } from "@/components/measure/ScoreDelta";
import { errorMessage } from "@/lib/api/client";
import { measureApi, pct, type Gap, type RetestResult } from "@/lib/api/measure";

type Stage =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "intro"; gap: Gap }
  | { kind: "running"; gap: Gap; sessionId: string }
  | { kind: "result"; result: RetestResult };

export default function RetestPage() {
  const { gapId } = useParams<{ gapId: string }>();
  const [stage, setStage] = useState<Stage>({ kind: "loading" });
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let cancelled = false;
    measureApi.gap(gapId).then(
      (gap) => {
        if (!cancelled) setStage({ kind: "intro", gap });
      },
      (e) => {
        if (!cancelled) setStage({ kind: "error", message: errorMessage(e) });
      },
    );
    return () => {
      cancelled = true;
    };
  }, [gapId, reloadKey]);

  async function begin(gap: Gap) {
    setBusy(true);
    setActionError(null);
    try {
      const started = await measureApi.startRetest(gap.gap_id);
      setStage({ kind: "running", gap, sessionId: started.session_id });
    } catch (e) {
      setActionError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  async function finish(sessionId: string) {
    setBusy(true);
    setActionError(null);
    try {
      setStage({ kind: "result", result: await measureApi.completeRetest(sessionId) });
    } catch (e) {
      setActionError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  const conceptName =
    stage.kind === "intro" || stage.kind === "running"
      ? stage.gap.concept_name
      : stage.kind === "result"
        ? stage.result.gap.concept_name
        : null;

  return (
    <PageShell
      title={conceptName ? `Retest: ${conceptName}` : "Retest"}
      description="Fresh questions on this topic, closed-book. Results come at the end."
    >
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
        <Card title="Ready to retest?">
          <p>
            Your PROVE IT score on this topic was <strong>{pct(stage.gap.independent_score)}</strong>
            {stage.gap.status === "closed" ? `, and you've since cleared it (${pct(stage.gap.latest_score)}).` : "."}
          </p>
          <ul className="mt-3 list-disc space-y-1 pl-5">
            <li>The questions are new: none of them appeared before.</li>
            <li>Closed-book: no notes, no AI, no textbook.</li>
            <li>Rate how sure you are before each answer.</li>
          </ul>
          <p role="alert" className="mt-3 min-h-6 font-medium text-gap-fg">
            {actionError ?? ""}
          </p>
          <Button size="lg" onClick={() => begin(stage.gap)} loading={busy}>
            Start retest
          </Button>
        </Card>
      )}

      {stage.kind === "running" && (
        <>
          <Banner tone="warning" title="Closed-book mode">
            No notes, no AI, no textbook.
          </Banner>
          <QuestionFlow
            sessionId={stage.sessionId}
            phase="retest"
            done={
              <Card title="Retest complete" description="Every answer is saved.">
                <p role="alert" className="min-h-6 font-medium text-gap-fg">
                  {actionError ?? ""}
                </p>
                <Button size="lg" onClick={() => finish(stage.sessionId)} loading={busy}>
                  See my result
                </Button>
              </Card>
            }
          />
        </>
      )}

      {stage.kind === "result" && <RetestOutcome result={stage.result} />}
    </PageShell>
  );
}

function RetestOutcome({ result }: { result: RetestResult }) {
  const closed = result.gap.status === "closed";
  return (
    <>
      <Card title="Your progress on this topic">
        <ScoreDelta before={result.initial_score} after={result.retest_score} size="lg" />
        <div className="mt-4">
          <MasteryBadge level={result.level} />
        </div>
        <p className="mt-4 text-lg">
          {closed
            ? "This gap is closed. You showed it on your own, with fresh questions."
            : "Not cleared yet. Review the passage from your book again, then retest when you're ready."}
        </p>
        <p className="mt-2 text-muted">
          You felt {pct(result.confidence)} sure, you got {pct(result.retest_score)} right.
        </p>
      </Card>
      <div className="flex flex-wrap gap-3">
        <LinkButton href={`/session/${result.gap.session_id}/gaps`} size="lg">
          Back to your gap map
        </LinkButton>
        {!closed && (
          <LinkButton href={`/fix/${result.gap.gap_id}`} variant="secondary" size="lg">
            Review this gap
          </LinkButton>
        )}
        <LinkButton href="/progress" variant="secondary" size="lg">
          See all progress
        </LinkButton>
      </div>
    </>
  );
}
