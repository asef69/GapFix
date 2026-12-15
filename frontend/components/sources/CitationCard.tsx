import type { EvidenceItem } from "@/lib/api/sources";

type CitationCardProps = {
  evidence: EvidenceItem;
  /** Deterministic reason from the backend; never written by the LLM. */
  whySelected: string | null;
};

/**
 * The source reference and the passage, exactly as retrieved.
 * Words from the student's book are set in a serif face; GapFix's own words
 * stay in the sans UI face, so the two are never confused.
 * Chapter and section come from the PDF's own table of contents and are left
 * out when it has none, never guessed.
 */
export function CitationCard({ evidence, whySelected }: CitationCardProps) {
  const where: Array<{ label: string; value: string }> = [];
  if (evidence.chapter) where.push({ label: "Chapter", value: evidence.chapter });
  if (evidence.section) where.push({ label: "Section", value: evidence.section });
  where.push({ label: "Page", value: evidence.page_display });

  return (
    <figure>
      <figcaption>
        <p className="font-semibold">{evidence.document_title}</p>
        <p className="mt-0.5 text-sm text-muted">
          {where.map((part, i) => (
            <span key={part.label}>
              {i > 0 && <span aria-hidden="true"> · </span>}
              <span className="sr-only">{part.label}: </span>
              <span className={part.label === "Page" ? "font-semibold text-foreground" : undefined}>
                {part.value}
              </span>
            </span>
          ))}
        </p>
      </figcaption>

      <blockquote className="mt-4 whitespace-pre-line border-l-[3px] border-foreground pl-5 font-serif text-[1.075rem] leading-8">
        {evidence.passage}
      </blockquote>

      {whySelected && (
        <p className="mt-4 text-sm text-muted">
          <span className="font-medium text-foreground">Why this page. </span>
          {whySelected}
        </p>
      )}
    </figure>
  );
}
