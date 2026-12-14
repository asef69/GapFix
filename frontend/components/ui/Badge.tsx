import type { ReactNode } from "react";
import { cn } from "@/lib/cn";

export type BadgeTone = "neutral" | "info" | "success" | "warning" | "gap";

const TONES: Record<BadgeTone, string> = {
  neutral: "bg-background text-foreground border-border",
  info: "bg-info-bg text-info-fg border-info-border",
  success: "bg-success-bg text-success-fg border-success-border",
  warning: "bg-warning-bg text-warning-fg border-warning-border",
  gap: "bg-gap-bg text-gap-fg border-gap-border",
};

type BadgeProps = {
  tone?: BadgeTone;
  /** Decorative glyph; the text label is what carries the meaning. */
  icon?: ReactNode;
  children: ReactNode;
  className?: string;
};

export function Badge({
  tone = "neutral",
  icon,
  children,
  className,
}: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-sm font-semibold",
        TONES[tone],
        className,
      )}
    >
      {icon && <span aria-hidden="true">{icon}</span>}
      {children}
    </span>
  );
}
