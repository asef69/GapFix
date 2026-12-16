"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Banner } from "@/components/ui/Banner";
import { LinkButton } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { ErrorState } from "@/components/ui/ErrorState";
import { PageShell } from "@/components/ui/PageShell";
import { Spinner } from "@/components/ui/Spinner";
import { ConfidenceGapCard } from "@/components/measure/ConfidenceGapCard";
import { ApiError, errorMessage } from "@/lib/api/client";
import { measureApi, pct, type Results } from "@/lib/api/measure";

type State =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "unfinished"; message: string }
  | { kind: "ready"; results: Results };

/** Results exist once PROVE IT is complete; finishing is idempotent on the server. */
async function loadResults(sessionId: string): Promise<State> {
  try {
    return { kind: "ready", results: await measureApi.results(sessionId) };
  } catch (e) {
    if (!(e instanceof ApiError && e.code === "results_not_ready")) {
      return { kind: "error", message: errorMessage(e) };
    }
  }
  try {
    return { kind: "ready", results: await measureApi.completeProve(sessionId) };
  } catch (e) {
    if (e instanceof ApiError && ["check_incomplete", "prove_not_started"].includes(e.code)) {
      return { kind: "unfinished", message: e.message };
    }
    return { kind: "error", message: errorMessage(e) };
  }
}

export default function ResultsPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const [state, setState] = useState<State>({ kind: "loading" });
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let cancelled = false;
    loadResults(sessionId).then((s) => {
      if (!cancelled) setState(s);
    });
    return () => {
      cancelled = true;
    };
  }, [sessionId, reloadKey]);

  if (state.kind === "loading") {
    return (
      <PageShell title="Your independent score">
        <div className="flex items-center gap-3 text-muted">
          <Spinner label="Scoring your check" /> Scoring your check…
        </div>
      </PageShell>
    );
  }
  if (state.kind === "error") {
    return (
      <PageShell title="Your independent score">
        <ErrorState
          message={state.message}
          onRetry={() => {
            setState({ kind: "loading" });
            setReloadKey((k) => k + 1);
          }}
        />
      </PageShell>
    );
  }
  if (state.kind === "unfinished") {
    return (
      <PageShell title="Your independent score">
        <Banner tone="info" title="PROVE IT isn't finished yet">
          {state.message}
          <div className="mt-3">
            <LinkButton href={`/session/${sessionId}/prove`} variant="secondary">
              Back to PROVE IT
            </LinkButton>
          </div>
        </Banner>
      </PageShell>
    );
  }

  const r = state.results;
  const gaps = r.concepts.filter((c) => c.level !== "cleared").length;

  return (
    <PageShell title="Your independent score" description="How you did on your own, closed-book, on fresh questions.">
      <Card>
        <p className="text-6xl font-bold tracking-tight">{pct(r.overall.score)}</p>
        <p className="mt-2 text-lg">
          You answered {r.overall.correct} of {r.overall.attempted} questions correctly on your own.
        </p>
        {r.practice && (
          <p className="mt-3 text-muted">
            Practice (help allowed): {r.practice.correct}/{r.practice.attempted} · PROVE IT (on your own):{" "}
            {pct(r.overall.score)}
          </p>
        )}
      </Card>

      <ConfidenceGapCard confidence={r.overall.confidence} score={r.overall.score} />

      <Card title="Summary">
        <p className="text-lg">{r.summary}</p>
        <LinkButton href={`/session/${sessionId}/gaps`} size="lg" className="mt-5">
          {gaps ? "See your gap map" : "See your topic map"}
        </LinkButton>
      </Card>
    </PageShell>
  );
}
