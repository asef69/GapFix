"use client";

import { useCallback, useEffect, useState, type ReactNode } from "react";
import { Banner } from "@/components/ui/Banner";
import { Button, LinkButton } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { ErrorState } from "@/components/ui/ErrorState";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { Spinner } from "@/components/ui/Spinner";
import { ApiError, errorMessage } from "@/lib/api/client";
import {
  measureApi,
  type AnswerResult,
  type QuestionView,
  type SessionPhase,
} from "@/lib/api/measure";
import { QuestionCard } from "./QuestionCard";

type FlowPhase = "warmup" | "practice" | "prove" | "retest";

const PHASE_LABEL: Record<SessionPhase, string> = {
  created: "topics",
  warmup: "warm-up",
  practice: "practice",
  prove: "PROVE IT",
  retest: "retest",
};

/** Where a session's current step lives. */
export function phaseHref(sessionId: string, phase: SessionPhase): string {
  if (phase === "created") return "/topics";
  if (phase === "retest") return "/progress";
  return `/session/${sessionId}/${phase}`;
}

type View =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "blocked"; message: string; href: string; linkLabel: string }
  | { kind: "question"; q: QuestionView }
  | { kind: "feedback"; q: QuestionView; result: AnswerResult; answer: string }
  | { kind: "done" };

type QuestionFlowProps = {
  sessionId: string;
  phase: FlowPhase;
  /** Shown once every question of the phase is answered. */
  done: ReactNode;
  /** Optional panel under the question (the practice helper slot). */
  aside?: (question: QuestionView, attempted: boolean) => ReactNode;
};

type Loaded = { view: View; confidence: number | null };

/** The next unanswered question of the phase, or "done". */
async function fetchNext(sessionId: string): Promise<Loaded> {
  const next = await measureApi.nextQuestion(sessionId);
  if (next.done || !next.question) return { view: { kind: "done" }, confidence: null };
  return { view: { kind: "question", q: next.question }, confidence: next.question.confidence };
}

/** Start the phase if needed (it's idempotent on the server), then load the first open question. */
async function prepare(sessionId: string, phase: FlowPhase): Promise<Loaded> {
  try {
    const session = await measureApi.session(sessionId);
    // Retest sessions are created already in their phase (POST /api/gaps/{id}/retest).
    if (session.phase !== phase && phase !== "retest") {
      try {
        await measureApi.startPhase(sessionId, phase);
      } catch (e) {
        if (e instanceof ApiError && ["closed_book_locked", "phase_passed", "session_complete"].includes(e.code)) {
          return {
            view: {
              kind: "blocked",
              message: e.message,
              href: session.completed_at ? `/session/${sessionId}/results` : phaseHref(sessionId, session.phase),
              linkLabel: session.completed_at ? "See your results" : `Go to ${PHASE_LABEL[session.phase]}`,
            },
            confidence: null,
          };
        }
        throw e;
      }
    }
    return await fetchNext(sessionId);
  } catch (e) {
    return { view: { kind: "error", message: errorMessage(e) }, confidence: null };
  }
}

export function QuestionFlow({ sessionId, phase, done, aside }: QuestionFlowProps) {
  const [view, setView] = useState<View>({ kind: "loading" });
  const [confidence, setConfidence] = useState<number | null>(null);
  const [savingConfidence, setSavingConfidence] = useState(false);
  const [answer, setAnswer] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  const apply = useCallback((loaded: Loaded) => {
    setView(loaded.view);
    setConfidence(loaded.confidence);
    setAnswer("");
    setError(null);
  }, []);

  useEffect(() => {
    let cancelled = false;
    prepare(sessionId, phase).then((loaded) => {
      if (!cancelled) apply(loaded);
    });
    return () => {
      cancelled = true;
    };
  }, [sessionId, phase, reloadKey, apply]);

  const showNext = useCallback(async () => {
    apply(await fetchNext(sessionId));
  }, [sessionId, apply]);

  async function chooseConfidence(value: number) {
    if (view.kind !== "question") return;
    const previous = confidence;
    setConfidence(value);
    setSavingConfidence(true);
    setError(null);
    try {
      await measureApi.setConfidence(view.q.question_id, value);
    } catch (e) {
      setConfidence(previous);
      setError(errorMessage(e));
    } finally {
      setSavingConfidence(false);
    }
  }

  async function submit() {
    if (view.kind !== "question") return;
    const q = view.q;
    setSubmitting(true);
    setError(null);
    try {
      const result = await measureApi.submitAnswer(q.question_id, answer);
      if (result.is_correct === null) {
        await showNext(); // PROVE IT: no feedback until the whole check is done
      } else {
        setView({ kind: "feedback", q, result, answer: answer.trim() });
      }
    } catch (e) {
      if (e instanceof ApiError && e.code === "already_answered") {
        await showNext();
        return;
      }
      if (e instanceof ApiError && e.code === "confidence_required") setConfidence(null);
      setError(errorMessage(e));
    } finally {
      setSubmitting(false);
    }
  }

  async function goNext() {
    setView({ kind: "loading" });
    try {
      await showNext();
    } catch (e) {
      setView({ kind: "error", message: errorMessage(e) });
    }
  }

  if (view.kind === "loading") {
    return (
      <div className="flex items-center gap-3 text-muted">
        <Spinner label="Loading question" /> Loading…
      </div>
    );
  }
  if (view.kind === "error") {
    return (
      <ErrorState
        message={view.message}
        onRetry={() => {
          setView({ kind: "loading" });
          setReloadKey((k) => k + 1);
        }}
      />
    );
  }
  if (view.kind === "blocked") {
    return (
      <Banner tone="info" title={view.message}>
        <LinkButton href={view.href} variant="secondary" className="mt-3">
          {view.linkLabel}
        </LinkButton>
      </Banner>
    );
  }
  if (view.kind === "done") {
    return <>{done}</>;
  }

  const q = view.q;
  const answeredSoFar = view.kind === "feedback" ? q.number : q.number - 1;

  return (
    <div className="space-y-4">
      <ProgressBar value={(answeredSoFar / q.total) * 100} label={`${answeredSoFar} of ${q.total} answered`} showValue={false} />

      {view.kind === "question" ? (
        <QuestionCard
          key={q.question_id}
          question={q}
          confidence={confidence}
          savingConfidence={savingConfidence}
          onConfidence={chooseConfidence}
          answer={answer}
          onAnswerChange={setAnswer}
          onSubmit={submit}
          submitting={submitting}
          error={error}
        />
      ) : (
        <Feedback q={q} result={view.result} answer={view.answer} onNext={goNext} isLast={q.number === q.total} />
      )}

      {aside?.(q, view.kind === "feedback")}
    </div>
  );
}

function Feedback({
  q,
  result,
  answer,
  onNext,
  isLast,
}: {
  q: QuestionView;
  result: AnswerResult;
  answer: string;
  onNext: () => void;
  isLast: boolean;
}) {
  return (
    <Card>
      <p className="text-sm font-medium text-muted">
        Question {q.number} of {q.total} · {q.concept_name}
      </p>
      <p className="mt-3 whitespace-pre-line text-lg">{q.prompt}</p>
      <div className="mt-4">
        {result.is_correct ? (
          <Banner tone="success" title="Correct.">
            Your answer: {answer}
          </Banner>
        ) : (
          <Banner tone="warning" title="Not quite yet.">
            Your answer: {answer}. The answer is <strong>{result.correct_answer}</strong>.
          </Banner>
        )}
      </div>
      <Button className="mt-4" onClick={onNext} autoFocus>
        {isLast ? "Finish" : "Next question"}
      </Button>
    </Card>
  );
}
