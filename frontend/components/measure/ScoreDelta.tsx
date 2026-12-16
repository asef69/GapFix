import { cn } from "@/lib/cn";
import { pct } from "@/lib/api/measure";

type ScoreDeltaProps = {
  before: number;
  after: number;
  size?: "md" | "lg";
};

/** "40% → 80%  (+40 points)". The change is in words too, not only color. */
export function ScoreDelta({ before, after, size = "md" }: ScoreDeltaProps) {
  const diff = Math.round(after - before);
  const change = diff > 0 ? `+${diff} points` : diff < 0 ? `${diff} points` : "no change";
  return (
    <p
      className={cn("flex flex-wrap items-baseline gap-x-3", size === "lg" ? "text-4xl font-bold" : "text-xl font-semibold")}
      aria-label={`From ${pct(before)} to ${pct(after)}, ${change}`}
    >
      <span className="text-muted">{pct(before)}</span>
      <span aria-hidden="true">→</span>
      <span>{pct(after)}</span>
      <span
        className={cn(
          "text-base font-semibold",
          diff > 0 ? "text-success-fg" : diff < 0 ? "text-gap-fg" : "text-muted",
        )}
      >
        ({change})
      </span>
    </p>
  );
}
