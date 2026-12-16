import { Card } from "@/components/ui/Card";
import { pct } from "@/lib/api/measure";

type ConfidenceGapCardProps = {
  confidence: number;
  score: number;
  title?: string;
};

function message(gap: number): string {
  if (gap >= 10) return "You felt surer than your results show. That's useful to know before an exam.";
  if (gap <= -10) return "You knew more than you thought. You can trust yourself a little more.";
  return "Your sense of how well you know this matched your results.";
}

/** The confidence-gap reveal, framed as feedback: "You felt 90% sure, you got 55% right." */
export function ConfidenceGapCard({ confidence, score, title = "How sure you felt vs. how you did" }: ConfidenceGapCardProps) {
  const gap = Math.round(confidence - score);
  return (
    <Card title={title}>
      <p className="text-2xl font-bold leading-snug sm:text-3xl">
        You felt {pct(confidence)} sure, you got {pct(score)} right.
      </p>
      <dl className="mt-5 space-y-3">
        <Bar label="How sure you felt" value={confidence} className="bg-muted" />
        <Bar label="What you got right" value={score} className="bg-primary" />
      </dl>
      <p className="mt-4 text-muted">
        {gap === 0 ? "No gap. " : `A ${Math.abs(gap)}-point gap. `}
        {message(gap)}
      </p>
    </Card>
  );
}

function Bar({ label, value, className }: { label: string; value: number; className: string }) {
  const v = Math.max(0, Math.min(100, Math.round(value)));
  return (
    <div>
      <div className="flex justify-between text-sm font-medium">
        <dt>{label}</dt>
        <dd>{v}%</dd>
      </div>
      <div className="mt-1 h-3 w-full overflow-hidden rounded-full bg-border" aria-hidden="true">
        <div className={`h-full rounded-full ${className}`} style={{ width: `${v}%` }} />
      </div>
    </div>
  );
}
