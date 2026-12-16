/**
 * Typed calls for Dibya's API (concepts, sessions, questions).
 * Types mirror the Pydantic schemas in backend/app/assessment/router.py
 * and backend/app/concepts/router.py.
 */
import { api } from "./client";

export type QuestionPhase = "warmup" | "practice" | "prove" | "retest";
export type SessionPhase = "created" | QuestionPhase;
export type QuestionType = "number" | "root_set" | "pair";

export interface Concept {
  id: string;
  name: string;
  description: string;
  prerequisites: string[];
}

export interface PhaseProgress {
  answered: number;
  total: number;
}

export interface SessionState {
  session_id: string;
  phase: SessionPhase;
  concepts: { id: string; name: string }[];
  progress: Partial<Record<QuestionPhase, PhaseProgress>>;
  started_at: string;
  completed_at: string | null;
}

export interface QuestionView {
  question_id: string;
  session_id: string;
  phase: QuestionPhase;
  number: number;
  total: number;
  concept_id: string;
  concept_name: string;
  difficulty: number;
  question_type: QuestionType;
  prompt: string;
  confidence: number | null;
}

export interface NextQuestion {
  done: boolean;
  question: QuestionView | null;
}

export interface AnswerResult {
  question_id: string;
  phase: QuestionPhase;
  accepted: boolean;
  /** null in PROVE IT and retest: results come after the whole check. */
  is_correct: boolean | null;
  correct_answer: string | null;
}

const enc = encodeURIComponent;

export const measureApi = {
  concepts: () => api.get<Concept[]>("/api/concepts"),

  createSession: (conceptIds: string[]) =>
    api.post<SessionState>("/api/sessions", { concept_ids: conceptIds }),

  session: (sessionId: string) =>
    api.get<SessionState>(`/api/sessions/${enc(sessionId)}`),

  startPhase: (sessionId: string, phase: Exclude<QuestionPhase, "retest">) =>
    api.post<SessionState>(`/api/sessions/${enc(sessionId)}/phase/${phase}`),

  nextQuestion: (sessionId: string) =>
    api.get<NextQuestion>(`/api/sessions/${enc(sessionId)}/next-question`),

  setConfidence: (questionId: string, value: number) =>
    api.post<{ question_id: string; confidence: number }>(
      `/api/questions/${enc(questionId)}/confidence`,
      { value },
    ),

  submitAnswer: (questionId: string, answer: string) =>
    api.post<AnswerResult>(`/api/questions/${enc(questionId)}/answer`, { answer }),

  completeProve: (sessionId: string) =>
    api.post<Results>(`/api/sessions/${enc(sessionId)}/prove/complete`),

  results: (sessionId: string) => api.get<Results>(`/api/sessions/${enc(sessionId)}/results`),

  gapMap: (sessionId: string) => api.get<Results>(`/api/sessions/${enc(sessionId)}/gaps`),

  gap: (gapId: string) => api.get<Gap>(`/api/gaps/${enc(gapId)}`),

  startRetest: (gapId: string) =>
    api.post<{ retest_id: string; session_id: string; gap: Gap }>(`/api/gaps/${enc(gapId)}/retest`),

  completeRetest: (sessionId: string) =>
    api.post<RetestResult>(`/api/sessions/${enc(sessionId)}/retest/complete`),

  progress: () => api.get<{ items: ProgressItem[] }>("/api/progress"),
};

// ---------- Mastery (all scores and confidences 0–100; gaps in points) ----------

export type MasteryLevel = "cleared" | "needs_reinforcement" | "learning_gap";
export type GapType = "concept" | "procedure" | "transfer" | "concept_level";

export interface Stats {
  attempted: number;
  correct: number;
  score: number;
  confidence: number;
  confidence_gap: number;
}

export interface ConceptResult {
  concept_id: string;
  concept_name: string;
  level: MasteryLevel;
  gap_type: GapType | null;
  gap_type_text: string | null;
  stats: Stats;
  gap_id: string | null;
  gap_status: "open" | "closed" | null;
  latest_score: number | null;
}

export interface Results {
  session_id: string;
  overall: Stats;
  /** Practice ("homework") performance, when the student did the practice step. */
  practice: Stats | null;
  concepts: ConceptResult[];
  summary: string;
}

/** Contract C3 (first seven fields) plus extras. */
export interface Gap {
  gap_id: string;
  concept_id: string;
  concept_name: string;
  level: MasteryLevel;
  independent_score: number;
  confidence: number;
  confidence_gap: number;
  gap_type: GapType;
  gap_type_text: string;
  status: "open" | "closed";
  latest_score: number;
  session_id: string;
}

export interface RetestResult {
  gap: Gap;
  session_id: string;
  initial_score: number;
  retest_score: number;
  improvement: number;
  confidence: number;
  level: MasteryLevel;
}

export interface ProgressItem {
  concept_id: string;
  concept_name: string;
  before: number;
  after: number | null;
  improvement: number | null;
  level_now: MasteryLevel;
  status: "cleared" | "open" | "closed";
  gap_id: string | null;
}

export const pct = (n: number) => `${Math.round(n)}%`;

/** Format hints shown under the answer box. */
export const ANSWER_HINTS: Record<QuestionType, string> = {
  number: "Enter a number, for example 7, -1/2 or 0.25.",
  root_set: "Enter every solution, separated by commas, for example 3, -1/2.",
  pair: "Enter x and y as (x, y), for example (2, -3).",
};
