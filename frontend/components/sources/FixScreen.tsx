"use client";

import { useCallback, useEffect, useState, type ReactNode } from "react";
import { Badge, type BadgeTone } from "@/components/ui/Badge";
import { LinkButton } from "@/components/ui/Button";
import { ErrorState } from "@/components/ui/ErrorState";
import { Spinner } from "@/components/ui/Spinner";
import { ApiError, errorMessage } from "@/lib/api/client";
import { getGapSummary, getRemediation, type Gap, type GapLevel, type Remediation } from "@/lib/api/sources";
import { CitationCard } from "./CitationCard";
import { NoSourceNotice } from "./NoSourceNotice";
import { PageViewer } from "./PageViewer";

type State =
  | { kind: "loading" }
  | { kind: "not_found" }
  | { kind: "error"; message: string }
  | { kind: "ready"; remediation: Remediation; gap: Gap | null };

const LEVELS: Record<GapLevel, { label: string; tone: BadgeTone; icon: string }> = {
  cleared: { label: "Cleared", tone: "success", icon: "✓" },
  needs_reinforcement: { label: "Needs reinforcement", tone: "warning", icon: "◐" },
  learning_gap: { label: "Learning gap", tone: "gap", icon: "○" },
};

/** Same width as the site header, so the page and the passage can sit side by side. */
function Frame({ children }: { children: ReactNode }) {
  return <div className="mx-auto w-full max-w-5xl px-4 py-10">{children}</div>;
}

/** Fix screen: the gap → the passage and real page from the student's own material → retest. */
export function FixScreen({ gapId }: { gapId: string }) {
  const [state, setState] = useState<State>({ kind: "loading" });

  const load = useCallback(() => {
    return Promise.all([getRemediation(gapId), getGapSummary(gapId)])
      .then(([remediation, gap]) => setState({ kind: "ready", remediation, gap }))
      .catch((error: unknown) => {
        if (error instanceof ApiError && error.status === 404) setState({ kind: "not_found" });
        else setState({ kind: "error", message: errorMessage(error) });
      });
  }, [gapId]);

  useEffect(() => {
    load();
  }, [load]);

  if (state.kind === "loading") {
    return (
      <Frame>
        {/* Hidden while loading so the title doesn't jump when the concept name arrives. */}
        <h1 className="sr-only">Fix this gap</h1>
        <p className="flex items-center gap-3 text-muted">
          <Spinner label="Loading" />
          Finding the page in your material…
        </p>
      </Frame>
    );
  }

  if (state.kind === "not_found" || state.kind === "error") {
    return (
      <Frame>
        <div className="max-w-2xl">
          <h1 className="mb-6 text-3xl font-bold tracking-tight sm:text-4xl">Fix this gap</h1>
          {state.kind === "not_found" ? (
            <>
              <ErrorState
                title="We couldn't find this gap"
                message="It may belong to a different browser. Open it again from your progress page."
              />
              <LinkButton href="/progress" variant="secondary" className="mt-4">
                See your progress
              </LinkButton>
            </>
          ) : (
            <ErrorState
              message={state.message}
              onRetry={() => {
                setState({ kind: "loading" });
                load();
              }}
            />
          )}
        </div>
      </Frame>
    );
  }

  const { remediation, gap } = state;
  const evidence = remediation.status === "found" ? remediation.evidence : null;
  const level = gap ? LEVELS[gap.level] : null;
  const retestHref = `/retest/${encodeURIComponent(gapId)}`;

  return (
    <Frame>
      <header className="max-w-3xl">
        <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">{remediation.concept_name}</h1>
        {gap && level ? (
          <div className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-2 text-lg">
            <Badge tone={level.tone} icon={level.icon}>
              {level.label}
            </Badge>
            <p>
              You felt {Math.round(gap.confidence)}% sure, you got {Math.round(gap.independent_score)}% right.
            </p>
          </div>
        ) : (
          <p className="mt-2 text-lg text-muted">
            {evidence ? "Here's the source passage relevant to this gap." : "Review this topic, then retest."}
          </p>
        )}
      </header>

      {evidence ? (
        // Desktop: reading column (sticky) beside the page. Phone: one column ordered
        // passage → summary → page → retest, so the page isn't below the button.
        <div className="mt-10 grid gap-10 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] lg:gap-14">
          <div className="contents lg:sticky lg:top-8 lg:block lg:self-start">
            <div className="order-1">
              <CitationCard evidence={evidence} whySelected={remediation.why_selected} />
            </div>

            {remediation.explanation && (
              <div className="order-2 border-t border-border pt-6 lg:mt-8">
                <p className="leading-7">{remediation.explanation}</p>
                {remediation.explanation_source !== "fallback" && (
                  <p className="mt-2 text-sm text-muted">
                    GapFix&apos;s summary of the passage. Where they differ, your book is right.
                  </p>
                )}
              </div>
            )}

            <div className="order-4 lg:mt-8">
              <LinkButton href={retestHref} size="lg">
                Retest on fresh questions
              </LinkButton>
              <p className="mt-2 text-sm text-muted">New questions, not the ones you&apos;ve already seen.</p>
            </div>
          </div>

          <div className="order-3 lg:order-none">
            <PageViewer
              key={evidence.chunk_id}
              documentId={evidence.document_id}
              documentTitle={evidence.document_title}
              pageNumber={evidence.page_number}
              pageDisplay={evidence.page_display}
              chunkId={evidence.chunk_id}
            />
          </div>
        </div>
      ) : (
        <div className="mt-10">
          <NoSourceNotice conceptName={remediation.concept_name} retestHref={retestHref} />
        </div>
      )}
    </Frame>
  );
}
