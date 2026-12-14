import type { ReactNode } from "react";
import { cn } from "@/lib/cn";

type BannerTone = "info" | "warning" | "success";

const TONES: Record<BannerTone, { box: string; icon: string }> = {
  info: { box: "bg-info-bg text-info-fg border-info-border", icon: "ℹ" },
  warning: {
    box: "bg-warning-bg text-warning-fg border-warning-border",
    icon: "⚠",
  },
  success: {
    box: "bg-success-bg text-success-fg border-success-border",
    icon: "✓",
  },
};

type BannerProps = {
  tone?: BannerTone;
  title?: string;
  children?: ReactNode;
  className?: string;
};

export function Banner({
  tone = "info",
  title,
  children,
  className,
}: BannerProps) {
  const t = TONES[tone];
  return (
    <div
      role="status"
      className={cn("flex gap-3 rounded-lg border p-4", t.box, className)}
    >
      <span aria-hidden="true" className="text-lg leading-6">
        {t.icon}
      </span>
      <div>
        {title && <p className="font-semibold">{title}</p>}
        {children && <div className={title ? "mt-1" : undefined}>{children}</div>}
      </div>
    </div>
  );
}
