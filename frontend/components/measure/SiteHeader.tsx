"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/cn";

/** The GapFix loop, in order. `match` finds the current step from the URL. */
const STEPS: ReadonlyArray<{ label: string; match: RegExp }> = [
  { label: "Topics", match: /^\/topics/ },
  { label: "Upload", match: /^\/upload/ },
  { label: "Warm-up", match: /\/warmup/ },
  { label: "Practice", match: /\/practice/ },
  { label: "PROVE IT", match: /\/prove/ },
  { label: "Results", match: /\/results/ },
  { label: "Gap map", match: /\/gaps/ },
  { label: "Fix", match: /^\/fix/ },
  { label: "Retest", match: /^\/retest/ },
];

function Brand() {
  return (
    <Link href="/" className="text-xl font-bold tracking-tight">
      Gap<span className="text-primary">Fix</span>
    </Link>
  );
}

export function SiteHeader() {
  const pathname = usePathname();

  // Closed-book mode: no navigation, nothing to lean on.
  if (/\/prove/.test(pathname)) {
    return (
      <header className="border-b border-border bg-surface">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-3">
          <span className="text-xl font-bold tracking-tight">
            Gap<span className="text-primary">Fix</span>
          </span>
          <span className="font-semibold">PROVE IT · closed-book check</span>
        </div>
      </header>
    );
  }

  const current = STEPS.findIndex((s) => s.match.test(pathname));

  return (
    <header className="border-b border-border bg-surface">
      <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-x-6 gap-y-2 px-4 py-3">
        <Brand />
        {current >= 0 && (
          <nav aria-label="Progress through the GapFix loop">
            {/* Small screens: one line. */}
            <p className="text-sm font-medium md:hidden">
              Step {current + 1} of {STEPS.length}: {STEPS[current].label}
            </p>
            {/* Larger screens: full list. */}
            <ol className="hidden items-center gap-1 text-sm md:flex">
              {STEPS.map((step, i) => (
                <li
                  key={step.label}
                  aria-current={i === current ? "step" : undefined}
                  className={cn(
                    "rounded-full px-3 py-1",
                    i === current && "bg-primary font-semibold text-primary-foreground",
                    i < current && "text-foreground",
                    i > current && "text-muted",
                  )}
                >
                  <span className="sr-only">
                    {i < current ? "Done: " : i === current ? "Current: " : "Next: "}
                  </span>
                  {i < current && <span aria-hidden="true">✓ </span>}
                  {step.label}
                </li>
              ))}
            </ol>
          </nav>
        )}
      </div>
    </header>
  );
}
