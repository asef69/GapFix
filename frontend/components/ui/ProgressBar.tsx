import { cn } from "@/lib/cn";

type ProgressBarProps = {
  /** 0–100 */
  value: number;
  label: string;
  /** Show the percentage as text next to the label. */
  showValue?: boolean;
  className?: string;
};

export function ProgressBar({
  value,
  label,
  showValue = true,
  className,
}: ProgressBarProps) {
  const clamped = Math.max(0, Math.min(100, Math.round(value)));
  return (
    <div className={className}>
      <div className="mb-1 flex justify-between text-sm font-medium">
        <span>{label}</span>
        {showValue && <span>{clamped}%</span>}
      </div>
      <div
        role="progressbar"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={clamped}
        className="h-3 w-full overflow-hidden rounded-full bg-border"
      >
        <div
          className={cn("h-full rounded-full bg-primary transition-[width]")}
          style={{ width: `${clamped}%` }}
        />
      </div>
    </div>
  );
}
