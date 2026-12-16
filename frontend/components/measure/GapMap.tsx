import { Badge } from "@/components/ui/Badge";
import { LinkButton } from "@/components/ui/Button";
import { pct, type ConceptResult } from "@/lib/api/measure";
import { MasteryBadge } from "./MasteryBadge";

const SEVERITY = { learning_gap: 0, needs_reinforcement: 1, cleared: 2 } as const;

/** Every concept: Cleared, or a gap with its severity and a way to fix it. Gaps first. */
export function GapMap({ concepts }: { concepts: ConceptResult[] }) {
  const sorted = [...concepts].sort(
    (a, b) => SEVERITY[a.level] - SEVERITY[b.level] || a.stats.score - b.stats.score,
  );
  return (
    <ul className="space-y-4">
      {sorted.map((c) => (
        <li key={c.concept_id} className="rounded-xl border border-border bg-surface p-5 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-lg font-semibold">{c.concept_name}</h2>
            <MasteryBadge level={c.level} />
          </div>
          <p className="mt-2">
            On your own: <strong>{pct(c.stats.score)}</strong> ({c.stats.correct} of {c.stats.attempted}) · you felt{" "}
            {pct(c.stats.confidence)} sure
          </p>
          {c.gap_type_text && <p className="mt-1 text-muted">{c.gap_type_text}</p>}

          {c.gap_id && c.gap_status === "closed" && (
            <div className="mt-3">
              <Badge tone="success" icon="✓">
                Cleared after retest ({pct(c.latest_score ?? 0)})
              </Badge>
            </div>
          )}
          {c.gap_id && c.gap_status === "open" && (
            <div className="mt-4 flex flex-wrap gap-3">
              <LinkButton href={`/fix/${c.gap_id}`}>Fix this gap</LinkButton>
              <LinkButton href={`/retest/${c.gap_id}`} variant="secondary">
                Retest
              </LinkButton>
            </div>
          )}
        </li>
      ))}
    </ul>
  );
}
