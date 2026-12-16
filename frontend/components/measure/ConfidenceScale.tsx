"use client";

import { cn } from "@/lib/cn";

export const CONFIDENCE_OPTIONS = [
  { value: 20, label: "Guessing" },
  { value: 40, label: "Unsure" },
  { value: 60, label: "Fairly sure" },
  { value: 80, label: "Sure" },
  { value: 100, label: "Certain" },
] as const;

type ConfidenceScaleProps = {
  /** Unique per question, so radio groups never share state. */
  name: string;
  value: number | null;
  onChange: (value: number) => void;
  disabled?: boolean;
};

/**
 * Five-point confidence scale (20–100 %). Native radio buttons, so arrow keys,
 * Tab and screen readers work without extra code.
 */
export function ConfidenceScale({ name, value, onChange, disabled }: ConfidenceScaleProps) {
  return (
    <fieldset disabled={disabled}>
      <legend className="mb-2 font-semibold">
        How sure are you? <span className="font-normal text-muted">(choose before answering)</span>
      </legend>
      <div className="grid grid-cols-5 gap-2">
        {CONFIDENCE_OPTIONS.map((opt) => {
          const checked = value === opt.value;
          return (
            <label
              key={opt.value}
              className={cn(
                "flex cursor-pointer flex-col items-center rounded-lg border px-1 py-2 text-center",
                "has-[:focus-visible]:outline-3 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-primary",
                checked
                  ? "border-primary bg-primary text-primary-foreground"
                  : "border-border bg-surface hover:bg-info-bg",
              )}
            >
              <input
                type="radio"
                name={name}
                value={opt.value}
                checked={checked}
                onChange={() => onChange(opt.value)}
                className="sr-only"
              />
              <span className="text-lg font-bold">{opt.value}%</span>
              <span className="text-xs sm:text-sm">{opt.label}</span>
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}
