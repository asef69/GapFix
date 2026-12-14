/**
 * Slot for Asef's <HelpPanel /> (contract C7). The practice page renders this.
 *
 * It is off unless NEXT_PUBLIC_ENABLE_HELPER === "true". When Asef ships
 * components/sources/HelpPanel.tsx, replace the placeholder below with:
 *
 *   <HelpPanel questionId={questionId} conceptId={conceptId} attempted={attempted} />
 */
type HelpSlotProps = {
  questionId: string;
  conceptId: string;
  attempted: boolean;
};

export function HelpSlot({ questionId, conceptId, attempted }: HelpSlotProps) {
  if (process.env.NEXT_PUBLIC_ENABLE_HELPER !== "true") return null;
  return (
    <aside
      aria-label="Practice helper"
      data-question-id={questionId}
      data-concept-id={conceptId}
      data-attempted={attempted}
      className="rounded-xl border border-dashed border-border bg-surface p-4 text-muted"
    >
      Practice helper placeholder. Asef&apos;s HelpPanel goes here.
    </aside>
  );
}
