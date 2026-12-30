import type { GameQuestion, GameSession, GamificationAnswerResult, GamificationState } from "@/features/game/types";
import type { QuizGameGateway } from "@/features/game/contracts/quiz-game-gateway";

export const DEMO_LESSON_SLUG = "fruit-slash-demo";

const DEMO_QUESTIONS: (GameQuestion & { correctOptionId: string })[] = [
  {
    id: "demo-capital", content: "Thủ đô của Việt Nam là thành phố nào?", time_limit: 30, time_response: 0, tier: 1, is_boss: false,
    options: [{ id: "capital-hanoi", text: "Hà Nội" }, { id: "capital-hcm", text: "TP. Hồ Chí Minh" },
      { id: "capital-danang", text: "Đà Nẵng" }, { id: "capital-hue", text: "Huế" }],
    correctOptionId: "capital-hanoi",
  },
  {
    id: "demo-binary", content: "Hệ nhị phân sử dụng hai chữ số nào?", time_limit: 30, time_response: 0, tier: 1, is_boss: false,
    options: [{ id: "binary-12", text: "1 và 2" }, { id: "binary-01", text: "0 và 1" },
      { id: "binary-09", text: "0 và 9" }, { id: "binary-29", text: "2 và 9" }],
    correctOptionId: "binary-01",
  },
  {
    id: "demo-browser", content: "Ngôn ngữ nào dùng để định kiểu giao diện trang web?", time_limit: 30, time_response: 0, tier: 1, is_boss: false,
    options: [{ id: "browser-python", text: "Python" }, { id: "browser-sql", text: "SQL" },
      { id: "browser-html", text: "HTML" }, { id: "browser-css", text: "CSS" }],
    correctOptionId: "browser-css",
  },
];

function snapshot(index: number): GameQuestion | null {
  const item = DEMO_QUESTIONS[index];
  if (!item) return null;
  return { id: item.id, content: item.content, options: item.options?.map((option) => ({ ...option })),
    time_limit: item.time_limit, time_response: 0, tier: 1, is_boss: false };
}

/** Explicit offline-only source; no imports from API clients, cookies or database code. */
export function createDemoGateway(): QuizGameGateway {
  let saved: GameSession | null = null;
  let attempt = 0;
  const answered = new Map<string, { optionId: string; result: GamificationAnswerResult }>();
  const assertLesson = (slug: string) => { if (slug !== DEMO_LESSON_SLUG) throw new Error("Bài học demo không hợp lệ."); };
  const requireSession = (id: string) => {
    if (!saved || saved.id !== id) throw new Error("Không tìm thấy lượt demo.");
    return saved;
  };
  return {
    async active(slug) { assertLesson(slug); return saved?.status === "IN_PROGRESS" ? saved : null; },
    async session(id) { return requireSession(id); },
    async start(slug) {
      assertLesson(slug);
      if (saved?.status === "IN_PROGRESS") return saved;
      attempt++;
      answered.clear();
      const gamification: GamificationState = { lives: 3, gold: 0, points: 0, correct_count: 0,
        current_tier: 1, last_question_index: 0, boss_hp: 0, total_time_response: 0, final_score: 0, attempt_count: attempt };
      saved = { id: `fruit-demo-${attempt}`, user_id: 0, lesson_slug: slug, status: "IN_PROGRESS",
        started_at: new Date().toISOString(), current_question_index: 0, question_limit: DEMO_QUESTIONS.length,
        current_question: snapshot(0), gamification };
      return saved;
    },
    async answer(id, body) {
      const current = requireSession(id);
      const previous = answered.get(body.question_id);
      if (previous) {
        if (previous.optionId !== body.option_id) throw new Error("Câu demo này đã được trả lời.");
        return previous.result;
      }
      const index = current.current_question_index;
      const question = DEMO_QUESTIONS[index];
      if (current.status !== "IN_PROGRESS" || !question || question.id !== body.question_id ||
        (body.option_id !== "" && !question.options?.some((option) => option.id === body.option_id))) {
        throw new Error("Đáp án không thuộc câu demo hiện tại.");
      }
      const isCorrect = body.option_id === question.correctOptionId && body.time_response <= question.time_limit;
      const points = isCorrect ? 10 : 0;
      const before = current.gamification!;
      const nextIndex = index + 1;
      const lives = Math.max(0, before.lives - (isCorrect ? 0 : 1));
      const complete = nextIndex >= DEMO_QUESTIONS.length || lives === 0;
      const gamification: GamificationState = { ...before, lives, points: before.points + points,
        correct_count: before.correct_count + (isCorrect ? 1 : 0), last_question_index: nextIndex,
        total_time_response: before.total_time_response + body.time_response,
        final_score: complete ? before.points + points : 0 };
      const result: GamificationAnswerResult = { is_correct: isCorrect, points_gained: points, coins_gained: 0,
        correct_option_id: question.correctOptionId, is_game_over: complete,
        next_question: complete ? null : snapshot(nextIndex), updated_gamification: gamification };
      saved = { ...current, status: complete ? "COMPLETED" : "IN_PROGRESS", current_question_index: nextIndex,
        current_question: result.next_question, gamification, completed_at: complete ? new Date().toISOString() : null };
      answered.set(body.question_id, { optionId: body.option_id, result });
      return result;
    },
  };
}
