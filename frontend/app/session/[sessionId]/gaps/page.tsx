"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Banner } from "@/components/ui/Banner";
import { LinkButton } from "@/components/ui/Button";
import { ErrorState } from "@/components/ui/ErrorState";
import { PageShell } from "@/components/ui/PageShell";
import { Spinner } from "@/components/ui/Spinner";
import { GapMap } from "@/components/measure/GapMap";
import { ApiError, errorMessage } from "@/lib/api/client";
import { measureApi, type Results } from "@/lib/api/measure";

type State =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "not_ready" }
  | { kind: "ready"; results: Results };

export default function GapsPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const [state, setState] = useState<State>({ kind: "loading" });
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let cancelled = false;
    measureApi.gapMap(sessionId).then(
      (results) => {
        if (!cancelled) setState({ kind: "ready", results });
      },
      (e) => {
        if (cancelled) return;
        if (e instanceof ApiError && e.code === "results_not_ready") setState({ kind: "not_ready" });
        else setState({ kind: "error", message: errorMessage(e) });
      },
    );
    return () => {
      cancelled = true;
    };
  }, [sessionId, reloadKey]);

  return (
    <PageShell title="Your gap map" description="Each topic is either Cleared (80% or more on your own) or a gap to fix.">
      {state.kind === "loading" && (
        <div className="flex items-center gap-3 text-muted">
          <Spinner label="Loading gap map" /> Loading…
        </div>
      )}
      {state.kind === "error" && (
        <ErrorState
          message={state.message}
          onRetry={() => {
            setState({ kind: "loading" });
            setReloadKey((k) => k + 1);
          }}
        />
      )}
      {state.kind === "not_ready" && (
        <Banner tone="info" title="Finish PROVE IT first">
          The gap map comes from your closed-book check.
          <div className="mt-3">
            <LinkButton href={`/session/${sessionId}/results`} variant="secondary">
              Finish and see results
            </LinkButton>
          </div>
        </Banner>
      )}
      {state.kind === "ready" && (
        <>
          <p className="text-lg font-medium">{state.results.summary}</p>
          <GapMap concepts={state.results.concepts} />
          <LinkButton href="/progress" variant="secondary">
            See your progress
          </LinkButton>
        </>
      )}
    </PageShell>
  );
}
