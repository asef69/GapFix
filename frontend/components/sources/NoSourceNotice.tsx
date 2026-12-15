import { LinkButton } from "@/components/ui/Button";

type NoSourceNoticeProps = {
  conceptName: string;
  retestHref: string;
};

/** Honest state when retrieval found nothing reliable: no page, no guess. */
export function NoSourceNotice({ conceptName, retestHref }: NoSourceNoticeProps) {
  return (
    <div className="max-w-2xl border-l-[3px] border-warning-border pl-5">
      <p className="text-lg">
        Your uploaded material doesn&apos;t cover {conceptName.toLowerCase()} clearly
        enough to point you to a page, so we won&apos;t guess one.
      </p>
      <p className="mt-2 text-muted">
        Add the chapter that teaches it and open this fix again, or go straight to the retest.
      </p>
      <div className="mt-6 flex flex-wrap gap-3">
        <LinkButton href={retestHref}>Retest on fresh questions</LinkButton>
        <LinkButton href="/upload" variant="secondary">
          Add material
        </LinkButton>
      </div>
    </div>
  );
}
