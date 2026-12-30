import type { GameQuestion, GameSession, GamificationAnswerPatchIn, GamificationAnswerResult } from "@/features/game/types";
import type { QuizGameGateway } from "../contracts/quiz-game-gateway";

export interface QuizGameState {
  phase: "idle" | "loading" | "ready" | "submitting" | "result" | "complete" | "error";
  session: GameSession | null;
  question: GameQuestion | null;
  questionIndex: number;
  result: GamificationAnswerResult | null;
  selectedId: string | null;
  startedAt: number | null;
  error: string | null;
}

export const EMPTY_GAME: QuizGameState = {
  phase: "idle", session: null, question: null, questionIndex: 0, result: null,
  selectedId: null, startedAt: null, error: null,
};

export interface QuizSessionOptions { deferClock?: boolean }

export function createQuizGameSession(gateway: QuizGameGateway, lessonSlug: string, now = () => performance.now(), options: QuizSessionOptions = {}) {
  const initialClock = () => options.deferClock ? null : now();
  let state = EMPTY_GAME;
  let disposed = false;
  let busy = false;
  let lastTask: "load" | "play" | "answer" = "load";
  let pending: { id: string; body: GamificationAnswerPatchIn } | null = null;
  const listeners = new Set<() => void>();

  function publish(update: Partial<QuizGameState>) {
    if (disposed) return;
    state = { ...state, ...update };
    Array.from(listeners).forEach((listener) => listener());
  }

  function accept(session: GameSession | null, activate: boolean) {
    if (session && session.lesson_slug !== lessonSlug) throw new Error("Phiên chơi không thuộc bài học này.");
    if (!session) { pending = null; publish({ ...EMPTY_GAME }); return; }
    const complete = session.status === "COMPLETED";
    const question = complete ? null : session.current_question ?? null;
    if (!complete) validateQuestion(question);
    const sameQuestion = session.id === state.session?.id && question?.id === state.question?.id;
    pending = null;
    publish({ session, question, questionIndex: session.current_question_index ?? 0,
      phase: complete ? "complete" : "ready", result: null, selectedId: null, error: null,
      startedAt: activate ? (sameQuestion ? state.startedAt ?? initialClock() : initialClock()) : null });
  }

  async function run(task: typeof lastTask, operation: () => Promise<void>) {
    if (disposed || busy) return;
    busy = true;
    lastTask = task;
    publish({ phase: task === "answer" ? "submitting" : "loading", error: null });
    try { await operation(); }
    catch (error) { publish({ phase: "error", error: gameErrorMessage(error) }); }
    finally { busy = false; }
  }

  async function sendPending() {
    if (!pending) return;
    const request = pending;
    const result = await gateway.answer(request.id, request.body);
    if (disposed) return;
    // Correctness, score, lives and next question all come from the backend.
    publish({ phase: "result", result, error: null,
      session: state.session ? { ...state.session, gamification: result.updated_gamification,
        status: result.is_game_over ? "COMPLETED" : "IN_PROGRESS",
        current_question_index: result.updated_gamification.last_question_index,
        current_question: result.next_question } : null });
    pending = null;
  }

  const api = {
    getSnapshot: () => state,
    subscribe(listener: () => void) { listeners.add(listener); return () => { listeners.delete(listener); }; },
    load: () => run("load", async () => accept(await gateway.active(lessonSlug), false)),
    play: () => run("play", async () => {
      const active = await gateway.active(lessonSlug);
      if (disposed) return;
      accept(active ?? await gateway.start(lessonSlug), true);
    }),
    beginQuestion() {
      if (!disposed && !busy && state.phase === "ready" && state.startedAt === null) publish({ startedAt: now() });
    },
    submit(optionId: string) {
      if (disposed || busy || state.phase !== "ready" || !state.question || !state.session || state.startedAt === null) return Promise.resolve();
      if (optionId !== "" && !state.question.options?.some((option) => option.id === optionId)) return Promise.resolve();
      const elapsed = Math.max(0, (now() - state.startedAt) / 1000);
      pending = { id: state.session.id, body: { question_id: state.question.id, option_id: optionId, time_response: elapsed,
        activate_shield: false, activate_double_points: false } };
      publish({ selectedId: optionId });
      return run("answer", sendPending);
    },
    next() {
      if (busy || state.phase !== "result" || !state.result) return;
      if (state.result.is_game_over) { publish({ phase: "complete", question: null, startedAt: null }); return; }
      const question = state.result.next_question ?? null;
      try {
        validateQuestion(question);
        publish({ phase: "ready", question, questionIndex: state.result.updated_gamification.last_question_index ?? state.questionIndex + 1,
          result: null, selectedId: null, startedAt: initialClock(), error: null });
      } catch (error) { publish({ phase: "error", error: gameErrorMessage(error) }); lastTask = "load"; }
    },
    retry: (activate = false) => {
      if (lastTask === "answer" && pending) return run("answer", async () => {
        const current = await gateway.session(pending!.id);
        if (disposed) return;
        // A failed response may already have committed. Reconcile before retrying.
        if (current.status === "COMPLETED" || (current.current_question_index ?? 0) > state.questionIndex) {
          accept(current, true);
          return;
        }
        await sendPending();
      });
      return lastTask === "play" || activate ? api.play() : api.load();
    },
    restart: () => run("play", async () => {
      // Never replace an active session implicitly, including one in another tab.
      const active = await gateway.active(lessonSlug);
      if (disposed) return;
      accept(active ?? await gateway.start(lessonSlug), true);
    }),
    dispose() { disposed = true; listeners.clear(); },
  };
  return api;
}

function validateQuestion(question: GameQuestion | null) {
  if (!question || !question.content?.trim()) throw new Error("Không tải được câu hỏi hiện tại của phiên chơi.");
  if (question.options?.length !== 4 || new Set(question.options.map((option) => option.id)).size !== 4 ||
    question.options.some((option) => !option.id.trim())) {
    throw new Error("Trò chơi cần câu hỏi có đúng 4 đáp án với ID khác nhau. Hãy kiểm tra dữ liệu câu hỏi của bài học.");
  }
}

export function gameErrorMessage(error: unknown): string {
  const status = typeof error === "object" && error !== null && "status" in error ? error.status : null;
  if (status === 401) return "Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại để chơi.";
  if (status === 403) return "Bạn chưa có quyền truy cập phiên chơi này.";
  return error instanceof Error ? error.message : "Không thể kết nối dữ liệu game. Vui lòng thử lại.";
}

export type QuizGameSession = ReturnType<typeof createQuizGameSession>;
