/**
 * Typed calls for Asef's half of the backend: documents (upload, status,
 * page images), evidence (contract C2), remediation (C4), and Dibya's gap
 * API (C3), which the fix page reads for its summary.
 *
 * Shapes mirror the Pydantic schemas in backend/app/{documents,retrieval,remediation}.
 */

import { API_BASE_URL, ApiError, api } from "./client";

// ---------- Documents ----------

export type DocumentStatus = "uploaded" | "processing" | "ready" | "failed";

export type StudyDocument = {
  id: string;
  title: string;
  filename: string;
  status: DocumentStatus;
  page_count: number | null;
  chunk_count: number;
  has_page_labels: boolean;
  has_toc: boolean;
  low_text_pages: number;
  warnings: string[];
  error_message: string | null;
  created_at: string;
};

/** Same limit as the backend default (MAX_UPLOAD_MB). The backend re-checks. */
export const MAX_UPLOAD_MB = Number(process.env.NEXT_PUBLIC_MAX_UPLOAD_MB ?? 25);

export function listDocuments(): Promise<StudyDocument[]> {
  return api.get<StudyDocument[]>("/api/documents");
}

export function isProcessing(doc: StudyDocument): boolean {
  return doc.status === "uploaded" || doc.status === "processing";
}

/**
 * Upload one PDF. Uses XMLHttpRequest (not fetch) so the page can show upload
 * progress for large textbooks. Errors use the shared C9 shape.
 */
export function uploadDocument(
  file: File,
  onProgress?: (percent: number) => void,
): Promise<StudyDocument> {
  return new Promise((resolve, reject) => {
    const form = new FormData();
    form.append("file", file, file.name);

    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_BASE_URL}/api/documents`);
    xhr.withCredentials = true; // anonymous-student cookie
    xhr.responseType = "json";

    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable && onProgress) {
        onProgress(Math.round((event.loaded / event.total) * 100));
      }
    };
    xhr.onload = () => {
      const body: unknown = xhr.response;
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(body as StudyDocument);
        return;
      }
      const err = (body as { error?: { code?: unknown; message?: unknown } } | null)?.error;
      if (err && typeof err.code === "string" && typeof err.message === "string") {
        reject(new ApiError(err.code, err.message, xhr.status));
      } else {
        reject(new ApiError("unexpected_error", "The upload didn't go through. Please try again.", xhr.status));
      }
    };
    xhr.onerror = () =>
      reject(new ApiError("network_error", "Can't reach the server. Check your connection and try again.", 0));

    xhr.send(form);
  });
}

/** URL of the real page image, rendered by the backend. The cookie authorizes it. */
export function pageImageUrl(documentId: string, pageNumber: number): string {
  return `${API_BASE_URL}/api/documents/${encodeURIComponent(documentId)}/pages/${pageNumber}.png`;
}

/** A highlight box as fractions (0–1) of the page width and height. */
export type HighlightRect = { x0: number; y0: number; x1: number; y1: number };

export async function getHighlights(
  documentId: string,
  pageNumber: number,
  chunkId: string,
): Promise<HighlightRect[]> {
  const res = await api.get<{ rects: HighlightRect[] }>(
    `/api/documents/${encodeURIComponent(documentId)}/pages/${pageNumber}/highlights?chunk_id=${encodeURIComponent(chunkId)}`,
  );
  return res.rects;
}

// ---------- Evidence (C2) and remediation (C4) ----------

export type EvidenceItem = {
  document_id: string;
  document_title: string;
  chapter: string | null;
  section: string | null;
  /** Physical page in the PDF, 1-based. Used for the page image. */
  page_number: number;
  /** The page number printed in the book, when the PDF has one. */
  page_label: string | null;
  /** What to show the student: "p. 411" or "PDF page 12". */
  page_display: string;
  chunk_id: string;
  passage: string;
  score: number;
  concept_filter_relaxed: boolean;
};

export type Remediation = {
  gap_id: string;
  concept_id: string;
  concept_name: string;
  status: "found" | "no_reliable_source";
  explanation: string | null;
  explanation_source: "gemini" | "cache" | "fallback" | null;
  evidence: EvidenceItem | null;
  why_selected: string | null;
};

export function getRemediation(gapId: string): Promise<Remediation> {
  return api.post<Remediation>("/api/remediation", { gap_id: gapId });
}

// ---------- Gap (C3, Dibya's API) ----------

export type GapLevel = "cleared" | "needs_reinforcement" | "learning_gap";

export type Gap = {
  gap_id: string;
  concept_id: string;
  concept_name: string;
  level: GapLevel;
  /** 0–100 */
  independent_score: number;
  /** 0–100 */
  confidence: number;
  /** confidence − independent_score, in points */
  confidence_gap: number;
};

/** The gap summary is optional on the fix page: null if it can't be loaded. */
export async function getGapSummary(gapId: string): Promise<Gap | null> {
  try {
    return await api.get<Gap>(`/api/gaps/${encodeURIComponent(gapId)}`);
  } catch {
    return null;
  }
}
