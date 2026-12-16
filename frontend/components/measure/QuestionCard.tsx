"use client";

import { useEffect, useId, useRef, type FormEvent } from "react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { ANSWER_HINTS, type QuestionView } from "@/lib/api/measure";
import { ConfidenceScale } from "./ConfidenceScale";

type QuestionCardProps = {
  question: QuestionView;
  confidence: number | null;
  savingConfidence: boolean;
  onConfidence: (value: number) => void;
  answer: string;
  onAnswerChange: (value: string) => void;
  onSubmit: () => void;
  submitting: boolean;
  /** Friendly message from the server (format problem, confidence missing, ...). */
  error: string | null;
};

export function QuestionCard({
  question,
  confidence,
  savingConfidence,
  onConfidence,
  answer,
  onAnswerChange,
  onSubmit,
  submitting,
  error,
}: QuestionCardProps) {
  const inputId = useId();
  const hintId = useId();
  const errorId = useId();
  const inputRef = useRef<HTMLInputElement>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const locked = confidence === null;

  // Move focus to each new question so keyboard and screen-reader users start at the prompt.
  useEffect(() => {
    headingRef.current?.focus();
  }, [question.question_id]);

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!locked && answer.trim() && !submitting) onSubmit();
  }

  function insertRoot() {
    const el = inputRef.current;
    const start = el?.selectionStart ?? answer.length;
    const end = el?.selectionEnd ?? answer.length;
    onAnswerChange(answer.slice(0, start) + "√(" + answer.slice(end));
    requestAnimationFrame(() => {
      el?.focus();
      el?.setSelectionRange(start + 2, start + 2);
    });
  }

  return (
    <Card>
      <p className="text-sm font-medium text-muted">
        Question {question.number} of {question.total} · {question.concept_name}
      </p>
      <h2
        ref={headingRef}
        tabIndex={-1}
        className="mt-3 whitespace-pre-line text-xl font-semibold leading-relaxed"
      >
        {question.prompt}
      </h2>

      <div className="mt-6">
        <ConfidenceScale
          name={`confidence-${question.question_id}`}
          value={confidence}
          onChange={onConfidence}
          disabled={submitting}
        />
        <p aria-live="polite" className="mt-1 h-5 text-sm text-muted">
          {savingConfidence ? "Saving…" : ""}
        </p>
      </div>

      <form onSubmit={handleSubmit} className="mt-4">
        <label htmlFor={inputId} className="font-semibold">
          Your answer
        </label>
        <div className="mt-2 flex gap-2">
          <input
            ref={inputRef}
            id={inputId}
            type="text"
            inputMode="text"
            autoComplete="off"
            spellCheck={false}
            maxLength={60}
            value={answer}
            onChange={(e) => onAnswerChange(e.target.value)}
            disabled={locked || submitting}
            aria-describedby={`${hintId} ${error ? errorId : ""}`}
            aria-invalid={error ? true : undefined}
            className="w-full rounded-lg border border-border bg-surface px-3 py-2 text-lg disabled:cursor-not-allowed disabled:bg-background"
          />
          <Button
            variant="secondary"
            onClick={insertRoot}
            disabled={locked || submitting}
            aria-label="Insert square root symbol"
          >
            √
          </Button>
        </div>
        <p id={hintId} className="mt-1 text-sm text-muted">
          {locked ? "Choose how sure you are first. Then the answer box unlocks." : ANSWER_HINTS[question.question_type]}
        </p>
        <p id={errorId} role="alert" className="mt-2 min-h-6 font-medium text-gap-fg">
          {error ?? ""}
        </p>
        <Button
          type="submit"
          className="mt-2"
          loading={submitting}
          disabled={locked || savingConfidence || !answer.trim()}
        >
          Submit answer
        </Button>
      </form>
    </Card>
  );
}
