import { Badge, type BadgeTone } from "@/components/ui/Badge";
import type { MasteryLevel } from "@/lib/api/measure";

export const LEVEL_DISPLAY: Record<MasteryLevel, { label: string; icon: string; tone: BadgeTone }> = {
  cleared: { label: "Cleared", icon: "✓", tone: "success" },
  needs_reinforcement: { label: "Needs reinforcement", icon: "◐", tone: "warning" },
  learning_gap: { label: "Learning gap", icon: "○", tone: "gap" },
};

/** Mastery level as text + icon + color (never color alone). */
export function MasteryBadge({ level }: { level: MasteryLevel }) {
  const d = LEVEL_DISPLAY[level];
  return (
    <Badge tone={d.tone} icon={d.icon}>
      {d.label}
    </Badge>
  );
}
