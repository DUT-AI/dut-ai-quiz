import type { Page } from "@playwright/test";
import type { GameSession, GamificationAnswerPatchIn, GamificationAnswerResult } from "@/features/game/types";
import { ANSWER_RESULT, LESSON_SLUG, SESSION } from "./game-fixtures";

export async function installGameApi(page: Page, options: {
  active?: GameSession | null;
  results?: GamificationAnswerResult[];
  failAnswerOnce?: "before" | "after";
  startError?: string;
  activeError?: number;
} = {}) {
  const requests = { starts: [] as unknown[], answers: [] as GamificationAnswerPatchIn[], sessionReads: 0 };
  let active = options.active ?? null;
  let saved = active ?? SESSION;
  let answered = 0;
  let failed = false;
  const results = options.results ?? [ANSWER_RESULT];
  await page.route("**/api/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    if (path === "/api/v1/lessons") return route.fulfill({ json: [{ id: "lesson-test", name: "Python từ DB", slug: LESSON_SLUG, order: 0, has_game_questions: true, videos: [] }] });
    if (path === "/api/v1/game/sessions/active") {
      if (options.activeError) return route.fulfill({ status: options.activeError, json: { detail: "Session unavailable" } });
      return active ? route.fulfill({ json: active }) : route.fulfill({ status: 404, json: { detail: "No active session" } });
    }
    if (path === "/api/v1/game/sessions" && request.method() === "POST") {
      requests.starts.push(request.postDataJSON());
      if (options.startError) return route.fulfill({ status: 400, json: { detail: options.startError } });
      active = saved = SESSION;
      return route.fulfill({ json: saved });
    }
    if (path === `/api/v1/game/sessions/${SESSION.id}/answers` && request.method() === "PATCH") {
      requests.answers.push(request.postDataJSON());
      if (!failed && options.failAnswerOnce === "before") { failed = true; return route.abort("failed"); }
      const result = results[Math.min(answered++, results.length - 1)];
      saved = { ...SESSION, status: result.is_game_over ? "COMPLETED" : "IN_PROGRESS", current_question_index: result.updated_gamification.last_question_index,
        current_question: result.next_question, gamification: result.updated_gamification };
      active = result.is_game_over ? null : saved;
      if (!failed && options.failAnswerOnce === "after") { failed = true; return route.abort("failed"); }
      return route.fulfill({ json: result });
    }
    if (path === `/api/v1/game/sessions/${SESSION.id}`) { requests.sessionReads++; return route.fulfill({ json: saved }); }
    return route.fulfill({ status: 401, json: { detail: "Test-only API fixture" } });
  });
  return requests;
}
