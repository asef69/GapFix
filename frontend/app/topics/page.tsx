"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { Banner } from "@/components/ui/Banner";
import { Button, LinkButton } from "@/components/ui/Button";
import { EmptyState, ErrorState } from "@/components/ui/ErrorState";
import { PageShell } from "@/components/ui/PageShell";
import { Spinner } from "@/components/ui/Spinner";
import { api, errorMessage } from "@/lib/api/client";
import { measureApi, type Concept } from "@/lib/api/measure";
import { cn } from "@/lib/cn";

type Load =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "ready"; concepts: Concept[] };

/** True if the student already has a processed document (Asef's GET /api/documents). */
async function hasReadyDocument(): Promise<boolean> {
  try {
    const docs = await api.get<{ status: string }[]>("/api/documents");
    return docs.some((d) => d.status === "ready");
  } catch {
    return false;
  }
}

export default function TopicsPage() {
  const router = useRouter();
  const [load, setLoad] = useState<Load>({ kind: "loading" });
  const [selected, setSelected] = useState<string[]>([]);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // Set when the student has no ready document yet: offer upload or continue.
  const [needsUpload, setNeedsUpload] = useState<string | null>(null);

  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let cancelled = false;
    measureApi.concepts().then(
      (concepts) => {
        if (!cancelled) setLoad({ kind: "ready", concepts });
      },
      (e) => {
        if (!cancelled) setLoad({ kind: "error", message: errorMessage(e) });
      },
    );
    return () => {
      cancelled = true;
    };
  }, [reloadKey]);

  function toggle(id: string) {
    setSelected((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]));
  }

  async function start(e: FormEvent) {
    e.preventDefault();
    if (!selected.length) return;
    setCreating(true);
    setError(null);
    try {
      const session = await measureApi.createSession(selected);
      const warmup = `/session/${session.session_id}/warmup`;
      if (await hasReadyDocument()) {
        router.push(warmup);
      } else {
        setNeedsUpload(session.session_id);
      }
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setCreating(false);
    }
  }

  if (needsUpload) {
    const warmup = `/session/${needsUpload}/warmup`;
    return (
      <PageShell title="Add your learning materials" description="GapFix points you to the right page in your own books.">
        <Banner tone="info" title="No textbook uploaded yet">
          Upload a chapter or your notes so the fix step can show you the exact page. You can also continue now
          and upload later.
        </Banner>
        <div className="flex flex-wrap gap-3">
          <LinkButton href={`/upload?session=${encodeURIComponent(needsUpload)}`} size="lg">
            Upload materials
          </LinkButton>
          <LinkButton href={warmup} variant="secondary" size="lg">
            Continue without uploading
          </LinkButton>
        </div>
      </PageShell>
    );
  }

  return (
    <PageShell title="Choose your topics" description="Pick the algebra topics you worked on. You'll practise them, then prove them closed-book.">
      {load.kind === "loading" && (
        <div className="flex items-center gap-3 text-muted">
          <Spinner label="Loading topics" /> Loading topics…
        </div>
      )}
      {load.kind === "error" && (
        <ErrorState
          message={load.message}
          onRetry={() => {
            setLoad({ kind: "loading" });
            setReloadKey((k) => k + 1);
          }}
        />
      )}
      {load.kind === "ready" && load.concepts.length === 0 && (
        <EmptyState title="No topics available yet" />
      )}
      {load.kind === "ready" && load.concepts.length > 0 && (
        <form onSubmit={start} className="space-y-6">
          <fieldset>
            <legend className="sr-only">Topics</legend>
            <ul className="space-y-3">
              {load.concepts.map((c) => {
                const checked = selected.includes(c.id);
                return (
                  <li key={c.id}>
                    <label
                      className={cn(
                        "flex cursor-pointer gap-4 rounded-xl border bg-surface p-4",
                        "has-[:focus-visible]:outline-3 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-primary",
                        checked ? "border-primary ring-2 ring-primary" : "border-border hover:bg-info-bg",
                      )}
                    >
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={() => toggle(c.id)}
                        className="mt-1 h-5 w-5 accent-primary"
                      />
                      <span>
                        <span className="block font-semibold">{c.name}</span>
                        <span className="mt-1 block text-sm text-muted">{c.description}</span>
                      </span>
                    </label>
                  </li>
                );
              })}
            </ul>
          </fieldset>
          <p role="alert" className="min-h-6 font-medium text-gap-fg">
            {error ?? ""}
          </p>
          <div className="flex items-center gap-4">
            <Button type="submit" size="lg" loading={creating} disabled={!selected.length}>
              Start
            </Button>
            <span className="text-muted" aria-live="polite">
              {selected.length ? `${selected.length} selected` : "Select at least one topic"}
            </span>
          </div>
        </form>
      )}
    </PageShell>
  );
}
