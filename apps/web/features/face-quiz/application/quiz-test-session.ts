import type { TestQuestion } from "../contracts/quiz-test";
import { EXPRESSIONS, type Expression } from "../config/recognition";

export interface TestAnswer {
  questionId: string;
  optionId: string | null;
  expression: Expression | null;
  correct: boolean;
  elapsedMs: number;
}
export interface QuizTestState {
  phase: "idle" | "answering" | "feedback" | "complete";
  paused: boolean;
  questionIndex: number;
  turnKey: string;
  expressionOrder: readonly Expression[];
  remainingMs: number;
  answers: readonly TestAnswer[];
}
export const QUESTION_TIME_MS = 30000;
export function createQuizTestSession(questions: readonly TestQuestion[], now = () => performance.now(), random = Math.random) {
  if (!questions.length || new Set(questions.map(question => question.id)).size !== questions.length ||
    questions.some(question => question.options.length !== 4 ||
      new Set(question.options.map(option => option.id)).size !== 4 ||
      !question.options.some(option => option.id === question.correctOptionId))) {
    throw new Error("Bộ câu hỏi thử phải có ID riêng, bốn lựa chọn và đáp án đúng hợp lệ.");
  }
  let run = 0;
  let deadline = 0;
  let eligibleSince = 0;
  let state: QuizTestState = { phase: "idle", paused: false, questionIndex: 0, turnKey: "0:0", expressionOrder: [...EXPRESSIONS], remainingMs: QUESTION_TIME_MS, answers: [] };
  const listeners = new Set<() => void>();
  function publish(change: Partial<QuizTestState>) {
    state = { ...state, ...change };
    for (const listener of Array.from(listeners)) listener();
  }
  function begin(index: number) {
    const expressionOrder = [...EXPRESSIONS];
    for (let position = expressionOrder.length - 1; position > 0; position--) {
      const target = Math.floor(random() * (position + 1));
      [expressionOrder[position], expressionOrder[target]] = [expressionOrder[target], expressionOrder[position]];
    }
    eligibleSince = now();
    deadline = eligibleSince + QUESTION_TIME_MS;
    publish({ phase: "answering", paused: false, questionIndex: index, turnKey: run + ":" + index, expressionOrder, remainingMs: QUESTION_TIME_MS });
  }
  function answer(turnKey: string, optionId: string | null, capturedAt = now()) {
    if (state.phase !== "answering" || state.paused || turnKey !== state.turnKey ||
        !Number.isFinite(capturedAt) || capturedAt < eligibleSince || capturedAt > now()) return;
    const question = questions[state.questionIndex];
    if (optionId !== null && !question.options.some(option => option.id === optionId)) return;
    const remainingMs = Math.max(0, deadline - now());
    const selected = remainingMs === 0 ? null : optionId;
    // null is reserved for an actual timeout.
    if (selected === null && remainingMs > 0) return;
    publish({ phase: "feedback", remainingMs, answers: [...state.answers, {
      questionId: question.id, optionId: selected, correct: selected === question.correctOptionId,
      expression: selected === null ? null : state.expressionOrder[question.options.findIndex(option => option.id === selected)],
      elapsedMs: QUESTION_TIME_MS - remainingMs,
    }] });
  }
  return {
    getSnapshot: () => state,
    subscribe(listener: () => void) { listeners.add(listener); return () => { listeners.delete(listener); }; },
    start() {
      run++;
      publish({ answers: [] });
      begin(0);
    },
    answer,
    answerExpression(turnKey: string, expression: Expression, capturedAt = now()) {
      const position = state.expressionOrder.indexOf(expression);
      if (position < 0) return;
      answer(turnKey, questions[state.questionIndex].options[position].id, capturedAt);
    },
    tick() {
      if (state.phase !== "answering" || state.paused) return;
      const remainingMs = Math.max(0, deadline - now());
      if (remainingMs === 0) answer(state.turnKey, null);
      else publish({ remainingMs });
    },
    pause() {
      if (state.paused || (state.phase !== "answering" && state.phase !== "feedback")) return;
      if (state.phase === "answering") {
        const remainingMs = Math.max(0, deadline - now());
        if (remainingMs === 0) answer(state.turnKey, null);
        else publish({ remainingMs });
      }
      publish({ paused: true });
    },
    resume() {
      if (!state.paused) return;
      eligibleSince = now();
      deadline = eligibleSince + state.remainingMs;
      publish({ paused: false });
    },
    next(turnKey: string) {
      if (state.phase !== "feedback" || state.paused || state.turnKey !== turnKey) return;
      if (state.questionIndex + 1 === questions.length) publish({ phase: "complete" });
      else begin(state.questionIndex + 1);
    },
  };
}
