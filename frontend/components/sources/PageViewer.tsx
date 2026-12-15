"use client";

import { useEffect, useState, type KeyboardEvent } from "react";
import { Button } from "@/components/ui/Button";
import { Spinner } from "@/components/ui/Spinner";
import { getHighlights, pageImageUrl, type HighlightRect } from "@/lib/api/sources";

const ZOOMS = [1, 1.25, 1.5, 2] as const;

type PageViewerProps = {
  documentId: string;
  documentTitle: string;
  /** Physical PDF page, 1-based. */
  pageNumber: number;
  /** "p. 411" or "PDF page 12". */
  pageDisplay: string;
  chunkId: string;
};

/**
 * The real page from the student's upload, rendered by the backend as an image,
 * with the cited lines marked like a highlighter pen. If the passage can't be
 * located on the page, nothing is marked (never a guessed box).
 *
 * Remount with a new `key` when the cited chunk changes.
 */
export function PageViewer({
  documentId,
  documentTitle,
  pageNumber,
  pageDisplay,
  chunkId,
}: PageViewerProps) {
  const [zoomIndex, setZoomIndex] = useState(0);
  const [rects, setRects] = useState<HighlightRect[] | null>(null);
  const [image, setImage] = useState<"loading" | "loaded" | "failed">("loading");

  useEffect(() => {
    let cancelled = false;
    getHighlights(documentId, pageNumber, chunkId)
      .then((found) => {
        if (!cancelled) setRects(found);
      })
      .catch(() => {
        if (!cancelled) setRects([]);
      });
    return () => {
      cancelled = true;
    };
  }, [documentId, pageNumber, chunkId]);

  const zoom = ZOOMS[zoomIndex];
  const zoomIn = () => setZoomIndex((i) => Math.min(i + 1, ZOOMS.length - 1));
  const zoomOut = () => setZoomIndex((i) => Math.max(i - 1, 0));

  function onKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "+" || event.key === "=") {
      event.preventDefault();
      zoomIn();
    } else if (event.key === "-") {
      event.preventDefault();
      zoomOut();
    } else if (event.key === "0") {
      event.preventDefault();
      setZoomIndex(0);
    }
  }

  return (
    <section aria-label={`${pageDisplay} of ${documentTitle}`}>
      <div className="mb-3 flex items-center justify-between gap-3">
        <p className="text-sm text-muted">
          Your upload, <span className="font-semibold text-foreground">{pageDisplay}</span>
        </p>
        {image !== "failed" && (
          <div className="flex items-center gap-1" role="group" aria-label="Zoom">
            <Button variant="ghost" onClick={zoomOut} disabled={zoomIndex === 0} aria-label="Zoom out" className="px-3 py-1">
              −
            </Button>
            <span className="w-12 text-center text-sm tabular-nums" aria-live="polite">
              {Math.round(zoom * 100)}%
            </span>
            <Button
              variant="ghost"
              onClick={zoomIn}
              disabled={zoomIndex === ZOOMS.length - 1}
              aria-label="Zoom in"
              className="px-3 py-1"
            >
              +
            </Button>
          </div>
        )}
      </div>

      {image === "failed" ? (
        <p className="border-y border-border py-6 text-muted">
          The page image didn&apos;t load. The quoted passage is the exact text from {pageDisplay}.
        </p>
      ) : (
        <>
          {/* Scrolls sideways only when zoomed in, so the mouse wheel still scrolls the page. */}
          <div
            tabIndex={0}
            onKeyDown={onKeyDown}
            aria-label="Page image. Plus and minus keys zoom."
            className="overflow-x-auto"
          >
            <div
              className="relative bg-white shadow-[0_1px_2px_rgba(15,23,42,0.08),0_12px_32px_-12px_rgba(15,23,42,0.28)] ring-1 ring-border"
              style={{ width: `${zoom * 100}%` }}
            >
              {/* Plain <img>: the image is served by our API with the student's cookie,
                  which next/image's server-side optimizer wouldn't send. */}
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={pageImageUrl(documentId, pageNumber)}
                alt={`${pageDisplay} of ${documentTitle}`}
                className="block h-auto w-full"
                onLoad={() => setImage("loaded")}
                onError={() => setImage("failed")}
              />
              {image === "loaded" &&
                rects?.map((r, i) => (
                  <span
                    key={i}
                    aria-hidden="true"
                    className="pointer-events-none absolute bg-yellow-300/55 mix-blend-multiply"
                    style={{
                      left: `${r.x0 * 100}%`,
                      top: `${r.y0 * 100}%`,
                      width: `${(r.x1 - r.x0) * 100}%`,
                      height: `${(r.y1 - r.y0) * 100}%`,
                    }}
                  />
                ))}
              {image === "loading" && (
                <div className="flex aspect-[3/4] items-center justify-center text-muted">
                  <Spinner label="Loading the page" />
                </div>
              )}
            </div>
          </div>
          {image === "loaded" && rects !== null && (
            <p className="mt-3 text-sm text-muted">
              {rects.length > 0
                ? "Highlighted: the lines quoted here."
                : "The quoted lines couldn't be pinned to exact spots on this page, so nothing is highlighted."}
            </p>
          )}
        </>
      )}
    </section>
  );
}
