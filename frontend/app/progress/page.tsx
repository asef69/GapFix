"use client";

import { useEffect, useState } from "react";
import { LinkButton } from "@/components/ui/Button";
import { EmptyState, ErrorState } from "@/components/ui/ErrorState";
import { PageShell } from "@/components/ui/PageShell";
import { Spinner } from "@/components/ui/Spinner";
import { MasteryBadge } from "@/components/measure/MasteryBadge";
import { ScoreDelta } from "@/components/measure/ScoreDelta";
import { errorMessage } from "@/lib/api/client";
import { measureApi, pct, type ProgressItem } from "@/lib/api/measure";

type State =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "ready"; items: ProgressItem[] };

export default function ProgressPage() {
  const [state, setState] = useState<State>({ kind: "loading" });
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let cancelled = false;
    measureApi.progress().then(
      (r) => {
        if (!cancelled) setState({ kind: "ready", items: r.items });
      },
      (e) => {
        if (!cancelled) setState({ kind: "error", message: errorMessage(e) });
      },
    );
    return () => {
      cancelled = true;
    };
  }, [reloadKey]);

  return (
    <PageShell title="Your progress" description="Before and after, topic by topic. Every score is from a closed-book check.">
      {state.kind === "loading" && (
        <div className="flex items-center gap-3 text-muted">
          <Spinner label="Loading progress" /> Loading…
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
      {state.kind === "ready" && state.items.length === 0 && (
        <>
          <EmptyState title="No checks yet" message="Finish a PROVE IT check and your progress shows up here." />
          <LinkButton href="/topics">Choose topics</LinkButton>
        </>
      )}
      {state.kind === "ready" && state.items.length > 0 && (
        <ul className="space-y-4">
          {state.items.map((item) => (
            <li key={item.concept_id} className="rounded-xl border border-border bg-surface p-5 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="text-lg font-semibold">{item.concept_name}</h2>
                <MasteryBadge level={item.level_now} />
              </div>
              <div className="mt-3">
                {item.after !== null ? (
                  <ScoreDelta before={item.before} after={item.after} />
                ) : (
                  <p className="text-xl font-semibold">
                    {pct(item.before)}{" "}
                    <span className="text-base font-normal text-muted">
                      {item.status === "cleared" ? "· cleared in PROVE IT" : "· not retested yet"}
                    </span>
                  </p>
                )}
              </div>
              {item.gap_id && item.status === "open" && (
                <div className="mt-4 flex flex-wrap gap-3">
                  <LinkButton href={`/fix/${item.gap_id}`}>Fix this gap</LinkButton>
                  <LinkButton href={`/retest/${item.gap_id}`} variant="secondary">
                    Retest
                  </LinkButton>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </PageShell>
  );
}
