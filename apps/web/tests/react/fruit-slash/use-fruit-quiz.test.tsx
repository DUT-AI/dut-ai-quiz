import { act, renderHook } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { type ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiGet, apiPatch, apiPost } from "@/lib/api";
import { useFruitQuiz } from "../../../features/fruit-slash/hooks/use-fruit-quiz";
import { createFruitChoices } from "../../../features/fruit-slash/fruit-catalog";
import type { GameSession, GamificationAnswerPatchIn, GamificationAnswerResult } from "../../../features/game/types";
import { ANSWER_RESULT, LESSON_SLUG, QUESTION, SESSION } from "../../../features/motion-quiz/tests/game-fixtures";

vi.mock("@/lib/api", () => ({ apiGet: vi.fn(), apiPost: vi.fn(), apiPatch: vi.fn() }));

const clients: QueryClient[] = [];
const unmounts: (() => void)[] = [];
function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((done) => { resolve = done; });
  return { promise, resolve };
}

function setup(options: { active?: GameSession | null; failure?: "before" | "after"; activeError?: number; startError?: string; pending?: Promise<GamificationAnswerResult> } = {}) {
  let active = options.active ?? null;
  let saved = active ?? SESSION;
  let failed = false;
  const payloads: GamificationAnswerPatchIn[] = [];
  vi.mocked(apiGet).mockImplementation(async (path: string) => {
    if (path.includes("/active?")) {
      if (options.activeError) throw Object.assign(new Error("Unauthorized"), { status: options.activeError });
      if (!active) throw Object.assign(new Error("No active session"), { status: 404 });
      return active;
    }
    if (path === `/api/v1/game/sessions/${SESSION.id}`) return saved;
    throw new Error(`Unexpected GET ${path}`);
  });
  vi.mocked(apiPost).mockImplementation(async (path: string) => {
    if (path !== "/api/v1/game/sessions") throw new Error(`Unexpected POST ${path}`);
    if (options.startError) throw new Error(options.startError);
    active = saved = SESSION;
    return saved;
  });
  vi.mocked(apiPatch).mockImplementation(async (path, body) => {
    expect(path).toBe(`/api/v1/game/sessions/${SESSION.id}/answers`);
    payloads.push(body as GamificationAnswerPatchIn);
    if (!failed && options.failure === "before") { failed = true; throw new Error("Network interrupted"); }
    const result = options.pending ? await options.pending : ANSWER_RESULT;
    active = saved = { ...SESSION, current_question_index: result.updated_gamification.last_question_index,
      current_question: result.next_question, gamification: result.updated_gamification, status: result.is_game_over ? "COMPLETED" : "IN_PROGRESS" };
    if (!failed && options.failure === "after") { failed = true; throw new Error("Response lost"); }
    return result;
  });
  const client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 }, mutations: { retry: false } } });
  clients.push(client);
  const wrapper = ({ children }: { children: ReactNode }) => <QueryClientProvider client={client}>{children}</QueryClientProvider>;
  const hook = renderHook(() => useFruitQuiz(LESSON_SLUG), { wrapper });
  unmounts.push(hook.unmount);
  return { ...hook, payloads };
}

async function flush() { await act(async () => { await vi.advanceTimersByTimeAsync(0); }); }
async function advance(ms: number) { await act(async () => { await vi.advanceTimersByTimeAsync(ms); }); }

describe("fruit quiz real game API integration", () => {
  beforeEach(() => { vi.clearAllMocks(); vi.useFakeTimers(); Object.defineProperty(document, "hidden", { value: false, configurable: true }); });
  afterEach(() => { unmounts.splice(0).forEach((unmount) => unmount()); clients.splice(0).forEach((client) => client.clear()); vi.useRealTimers(); });

  it("opening only reads active state; explicit Play creates and texture loading does not consume time", async () => {
    const f = setup();
    await flush();
    expect(apiPost).not.toHaveBeenCalled();
    await act(async () => { await f.result.current.play(); });
    expect(apiPost).toHaveBeenCalledWith("/api/v1/game/sessions", { lesson_slug: LESSON_SLUG });
    expect(f.result.current.state.question?.id).toBe(QUESTION.id);
    await advance(5000);
    expect(f.result.current.state.startedAt).toBeNull();
    expect(f.payloads).toHaveLength(0);
    act(() => { f.result.current.beginQuestion(); });
    expect(f.result.current.state.startedAt).toBe(5000);
  });

  it("fruit variants submit real option IDs once and cannot advance before the server responds", async () => {
    const pending = deferred<GamificationAnswerResult>();
    const f = setup({ pending: pending.promise });
    await flush();
    await act(async () => { await f.result.current.play(); });
    act(() => { f.result.current.beginQuestion(); });
    await advance(1200);
    const fruits = createFruitChoices(QUESTION.options!.map((option) => option.id));
    act(() => { f.result.current.submit(fruits[0].optionId); f.result.current.submit(fruits[3].optionId); });
    await flush();
    expect(f.payloads).toEqual([{ question_id: QUESTION.id, option_id: "db-option-1", time_response: 1.2,
      activate_shield: false, activate_double_points: false }]);
    await advance(2000);
    expect(f.result.current.state.phase).toBe("submitting");
    expect(f.result.current.state.question?.id).toBe(QUESTION.id);
    pending.resolve(ANSWER_RESULT);
    await flush();
    expect(f.result.current.gamification?.points).toBe(123);
    expect(f.result.current.state.result?.is_correct).toBe(true);
    await advance(1499);
    expect(f.result.current.state.phase).toBe("result");
    await advance(1);
    expect(f.result.current.state.question?.id).toBe(ANSWER_RESULT.next_question?.id);
    expect(f.result.current.state.startedAt).toBeNull();
  });

  it("timeout sends one empty answer and waits for authoritative grading", async () => {
    const f = setup({ active: { ...SESSION, current_question: { ...QUESTION, time_limit: 1 } } });
    await flush();
    await act(async () => { await f.result.current.play(); });
    act(() => { f.result.current.beginQuestion(); });
    await advance(1000);
    expect(f.payloads).toHaveLength(1);
    expect(f.payloads[0]).toMatchObject({ question_id: QUESTION.id, option_id: "", time_response: 1 });
  });

  for (const failure of ["before", "after"] as const) {
    it(`reconciles a lost answer response ${failure} commit before retrying`, async () => {
      const f = setup({ failure });
      await flush();
      await act(async () => { await f.result.current.play(); });
      act(() => { f.result.current.beginQuestion(); });
      await advance(500);
      act(() => { f.result.current.submit("db-option-1"); });
      await flush();
      expect(f.result.current.state.phase).toBe("error");
      await advance(4000);
      act(() => { f.result.current.retry(); });
      await flush();
      expect(apiGet).toHaveBeenCalledWith(`/api/v1/game/sessions/${SESSION.id}`);
      if (failure === "after") {
        expect(f.payloads).toHaveLength(1);
        expect(f.result.current.state.question?.id).toBe(ANSWER_RESULT.next_question?.id);
      } else {
        expect(f.payloads).toHaveLength(2);
        expect(f.payloads[1]).toEqual(f.payloads[0]);
        expect(f.payloads[1].time_response).toBe(0.5);
      }
    });
  }

  it("exit and re-entry resume an active session and preserve the question clock", async () => {
    const f = setup({ active: SESSION });
    await flush();
    await act(async () => { await f.result.current.play(); });
    act(() => { f.result.current.beginQuestion(); });
    const startedAt = f.result.current.state.startedAt;
    await advance(500);
    act(() => { f.result.current.exit(); });
    await advance(5000);
    expect(f.payloads).toHaveLength(0);
    await act(async () => { await f.result.current.play(); });
    expect(f.result.current.state.startedAt).toBe(startedAt);
    expect(apiPost).not.toHaveBeenCalled();
  });

  it("authentication and empty-lesson errors never fall back to local practice data", async () => {
    const f = setup({ activeError: 401 });
    await flush();
    expect(f.result.current.state.error).toContain("đăng nhập");
    expect(f.result.current.state.question).toBeNull();
    expect(apiPost).not.toHaveBeenCalled();
    f.unmount();
    const other = setup({ startError: "Bài học chưa có câu hỏi GAME." });
    await flush();
    await act(async () => { await other.result.current.play(); });
    expect(other.result.current.state.error).toContain("chưa có câu hỏi GAME");
    expect(other.result.current.state.question).toBeNull();
  });

  it("hiding the tab stops play and a final server result completes the game", async () => {
    const pending = deferred<GamificationAnswerResult>();
    const f = setup({ pending: pending.promise });
    await flush();
    await act(async () => { await f.result.current.play(); });
    act(() => { f.result.current.beginQuestion(); });
    act(() => {
      Object.defineProperty(document, "hidden", { value: true, configurable: true });
      document.dispatchEvent(new Event("visibilitychange"));
    });
    expect(f.result.current.playing).toBe(false);
    Object.defineProperty(document, "hidden", { value: false, configurable: true });
    await act(async () => { await f.result.current.play(); });
    act(() => { f.result.current.submit("db-option-1"); });
    pending.resolve({ ...ANSWER_RESULT, is_game_over: true, next_question: null });
    await flush();
    await advance(1500);
    expect(f.result.current.state.phase).toBe("complete");
    expect(f.result.current.gamification?.points).toBe(123);
  });
});
