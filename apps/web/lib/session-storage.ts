import { parseServerDate } from "./datetime";
import { readStorageJson, removeStorageKey, writeStorageJson } from "./storage";
import type { ExamTile, QuizQuestion } from "./types";

const KEY = "dut_quiz_session";

export interface SavedSession {
  attemptId: string;
  selectedExam: ExamTile;
  expiresAt: string;
  questions: QuizQuestion[];
  currentQuestion: number;
  tabOutCount: number;
}

export function saveSession(data: SavedSession): void {
  writeStorageJson(KEY, data, "session");
}

export function loadSession(): SavedSession | null {
  return readStorageJson<SavedSession>(KEY, "session");
}

export function clearSession(): void {
  removeStorageKey(KEY, "session");
}

export function isSessionValid(s: SavedSession): boolean {
  return parseServerDate(s.expiresAt).getTime() > Date.now();
}
