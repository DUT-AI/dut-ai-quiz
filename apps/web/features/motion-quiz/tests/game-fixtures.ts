import type { GameQuestion, GameSession, GamificationAnswerResult, GamificationState } from "@/features/game/types";

// Test-only HTTP/application fixtures. Production always obtains these from the API.
export const LESSON_SLUG = "motion-api-test";
export const QUESTION: GameQuestion = {
  id: "00000000-0000-4000-8000-000000000001", content: "Câu hỏi từ API: **Python** là gì?", time_limit: 120,
  time_response: 0, tier: 1, is_boss: false,
  options: [
    { id: "db-option-1", text: "Ngôn ngữ lập trình" }, { id: "db-option-2", text: "Hệ điều hành" },
    { id: "db-option-3", text: "Trình duyệt" }, { id: "db-option-4", text: "Phần cứng" },
  ],
};
export const NEXT_QUESTION: GameQuestion = { ...QUESTION, id: "00000000-0000-4000-8000-000000000002", content: "Câu tiếp theo từ API: biến dùng để làm gì?" };
export const GAMIFICATION: GamificationState = { lives: 3, points: 0, correct_count: 0, last_question_index: 0,
  gold: 0, current_tier: 1, boss_hp: 0, total_time_response: 0, final_score: 0, attempt_count: 1 };
export const SESSION: GameSession = {
  id: "10000000-0000-4000-8000-000000000001", user_id: 1, lesson_slug: LESSON_SLUG,
  status: "IN_PROGRESS", started_at: "2026-11-28T00:00:00Z", current_question_index: 0,
  question_limit: 2, current_question: QUESTION, gamification: GAMIFICATION,
};
export const ANSWER_RESULT: GamificationAnswerResult = {
  is_correct: true, points_gained: 123, coins_gained: 10, is_game_over: false,
  correct_option_id: "db-option-1", next_question: NEXT_QUESTION,
  updated_gamification: { ...GAMIFICATION, points: 123, correct_count: 1, last_question_index: 1 },
};
