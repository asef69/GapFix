"use client";

import { useCallback, useEffect, useRef, useState, type ChangeEvent } from "react";
import { Badge } from "@/components/ui/Badge";
import { buttonClasses, LinkButton } from "@/components/ui/Button";
import { ErrorState } from "@/components/ui/ErrorState";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { Spinner } from "@/components/ui/Spinner";
import { errorMessage } from "@/lib/api/client";
import {
  isProcessing,
  listDocuments,
  MAX_UPLOAD_MB,
  uploadDocument,
  type StudyDocument,
} from "@/lib/api/sources";

const POLL_MS = 2000;

/** Client-side checks only save a round trip; the backend validates again. */
function checkFile(file: File): string | null {
  const looksLikePdf = file.type === "application/pdf" || file.name.toLowerCase().endsWith(".pdf");
  if (!looksLikePdf) return "only PDF files can be added.";
  if (file.size === 0) return "the file is empty.";
  if (file.size > MAX_UPLOAD_MB * 1024 * 1024) return `the file is larger than ${MAX_UPLOAD_MB} MB.`;
  return null;
}

function hasFiles(event: DragEvent): boolean {
  return Array.from(event.dataTransfer?.types ?? []).includes("Files");
}

type Uploading = { name: string; percent: number };

/** Upload screen: the student's material as a list; add PDFs by button or by dropping them anywhere. */
export function UploadScreen({ sessionId }: { sessionId: string | null }) {
  const [docs, setDocs] = useState<StudyDocument[] | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [uploading, setUploading] = useState<Uploading | null>(null);
  const [problems, setProblems] = useState<string[]>([]);
  const [dragging, setDragging] = useState(false);
  const busy = useRef(false);

  const refresh = useCallback(() => {
    return listDocuments()
      .then((list) => {
        setDocs(list);
        setLoadError(null);
      })
      .catch((error: unknown) => setLoadError(errorMessage(error)));
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  // While anything is still being read, check again every few seconds.
  const stillReading = docs?.some(isProcessing) ?? false;
  useEffect(() => {
    if (!stillReading) return;
    const timer = setTimeout(refresh, POLL_MS);
    return () => clearTimeout(timer);
  }, [stillReading, docs, refresh]);

  const uploadAll = useCallback(async (files: File[]) => {
    if (busy.current || files.length === 0) return;
    busy.current = true;
    const found: string[] = [];
    for (const file of files) {
      const problem = checkFile(file);
      if (problem) {
        found.push(`${file.name}: ${problem}`);
        continue;
      }
      setUploading({ name: file.name, percent: 0 });
      try {
        const doc = await uploadDocument(file, (percent) => setUploading({ name: file.name, percent }));
        setDocs((prev) => [doc, ...(prev ?? []).filter((d) => d.id !== doc.id)]);
      } catch (error) {
        found.push(`${file.name}: ${errorMessage(error)}`);
      }
    }
    setUploading(null);
    setProblems(found);
    busy.current = false;
  }, []);

  // Drop files anywhere on the page.
  useEffect(() => {
    let depth = 0;
    const onEnter = (e: DragEvent) => {
      if (!hasFiles(e)) return;
      depth += 1;
      setDragging(true);
    };
    const onLeave = (e: DragEvent) => {
      if (!hasFiles(e)) return;
      depth = Math.max(0, depth - 1);
      if (depth === 0) setDragging(false);
    };
    const onOver = (e: DragEvent) => {
      if (hasFiles(e)) e.preventDefault();
    };
    const onDrop = (e: DragEvent) => {
      if (!hasFiles(e)) return;
      e.preventDefault();
      depth = 0;
      setDragging(false);
      void uploadAll(Array.from(e.dataTransfer?.files ?? []));
    };
    window.addEventListener("dragenter", onEnter);
    window.addEventListener("dragleave", onLeave);
    window.addEventListener("dragover", onOver);
    window.addEventListener("drop", onDrop);
    return () => {
      window.removeEventListener("dragenter", onEnter);
      window.removeEventListener("dragleave", onLeave);
      window.removeEventListener("dragover", onOver);
      window.removeEventListener("drop", onDrop);
    };
  }, [uploadAll]);

  function onChoose(event: ChangeEvent<HTMLInputElement>) {
    const files = Array.from(event.target.files ?? []);
    event.target.value = ""; // allow choosing the same file again
    void uploadAll(files);
  }

  const readyCount = docs?.filter((d) => d.status === "ready").length ?? 0;
  const nextHref = sessionId ? `/session/${encodeURIComponent(sessionId)}/warmup` : "/topics";
  const isEmpty = docs !== null && docs.length === 0 && !uploading;

  return (
    <div className="mx-auto w-full max-w-3xl px-4 py-10">
      {dragging && (
        <div
          aria-hidden="true"
          className="pointer-events-none fixed inset-3 z-40 flex items-center justify-center rounded-2xl border-[3px] border-dashed border-primary bg-info-bg/90 text-2xl font-semibold text-info-fg"
        >
          Drop PDFs to add them
        </div>
      )}

      <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-4">
        <div className="max-w-xl">
          <h1 className="text-3xl font-bold tracking-tight">Your material</h1>
          <p className="mt-2 text-lg text-muted">
            GapFix only cites what you add here. When a topic needs work, it sends you to the exact
            page in these files.
          </p>
        </div>
        <label
          className={buttonClasses(
            "primary",
            "md",
            "cursor-pointer focus-within:outline focus-within:outline-3 focus-within:outline-offset-2 focus-within:outline-primary",
          )}
        >
          <input type="file" accept=".pdf,application/pdf" multiple className="sr-only" onChange={onChoose} />
          Add PDFs
        </label>
      </div>

      {problems.length > 0 && (
        <div role="alert" className="mt-6 border-l-[3px] border-gap-border pl-4 text-gap-fg">
          <p className="font-semibold">
            {problems.length === 1 ? "One file wasn't added" : `${problems.length} files weren't added`}
          </p>
          <ul className="mt-1 space-y-0.5">
            {problems.map((p) => (
              <li key={p}>{p}</li>
            ))}
          </ul>
        </div>
      )}

      <div className="mt-8">
        {loadError && !docs ? (
          <ErrorState message={loadError} onRetry={refresh} />
        ) : docs === null ? (
          <p className="flex items-center gap-3 border-y border-border py-6 text-muted">
            <Spinner label="Loading" />
            Loading your material…
          </p>
        ) : isEmpty ? (
          <div className="border-y border-border py-10">
            <p className="font-semibold">Nothing added yet.</p>
            <p className="mt-1 max-w-xl text-muted">
              Add the textbook chapters or class notes you study from, as PDFs of up to {MAX_UPLOAD_MB} MB
              each. You can also drop them anywhere on this page.
            </p>
          </div>
        ) : (
          <ul className="divide-y divide-border border-y border-border" aria-live="polite">
            {uploading && (
              <li className="py-4">
                <ProgressBar value={uploading.percent} label={`Uploading ${uploading.name}`} />
              </li>
            )}
            {docs.map((doc) => (
              <DocumentRow key={doc.id} doc={doc} />
            ))}
          </ul>
        )}
      </div>

      <div className="mt-10 flex flex-wrap items-center justify-between gap-4">
        <p className="text-muted">
          {readyCount > 0
            ? `${readyCount} ${readyCount === 1 ? "file is" : "files are"} ready.`
            : "Without material, fixes can't show you a page."}
        </p>
        {readyCount > 0 ? (
          <LinkButton href={nextHref} size="lg">
            {sessionId ? "Continue to warm-up" : "Continue"}
          </LinkButton>
        ) : (
          <LinkButton href={nextHref} variant="secondary">
            Skip for now
          </LinkButton>
        )}
      </div>
    </div>
  );
}

function DocumentRow({ doc }: { doc: StudyDocument }) {
  return (
    <li className="py-4">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <p className="truncate font-semibold">{doc.title}</p>
          <p className="truncate text-sm text-muted">
            {doc.filename}
            {doc.status === "ready" && doc.page_count !== null && ` · ${doc.page_count} pages`}
          </p>
        </div>
        <DocumentStatus doc={doc} />
      </div>

      {doc.status === "failed" && doc.error_message && (
        <p className="mt-2 text-sm text-gap-fg">{doc.error_message}</p>
      )}
      {doc.warnings.length > 0 && (
        <ul className="mt-2 space-y-0.5 text-sm text-warning-fg">
          {doc.warnings.map((w) => (
            <li key={w}>{w}</li>
          ))}
        </ul>
      )}
    </li>
  );
}

function DocumentStatus({ doc }: { doc: StudyDocument }) {
  if (doc.status === "ready") {
    return (
      <Badge tone="success" icon="✓" className="shrink-0">
        Ready
      </Badge>
    );
  }
  if (doc.status === "failed") {
    return (
      <Badge tone="gap" icon="⚠" className="shrink-0">
        Couldn&apos;t read
      </Badge>
    );
  }
  return (
    <span className="flex shrink-0 items-center gap-2 text-sm text-muted">
      <Spinner size="sm" label="Reading" />
      Reading pages…
    </span>
  );
}
