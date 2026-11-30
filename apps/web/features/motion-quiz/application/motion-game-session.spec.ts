import { test, expect } from "@playwright/test";
import type { GameSession, GamificationAnswerPatchIn } from "@/features/game/types";
import type { MotionGameGateway } from "../contracts/motion-game-gateway";
import { ANSWER_RESULT, LESSON_SLUG, NEXT_QUESTION, QUESTION, SESSION } from "../tests/game-fixtures";
import { createMotionGameSession } from "./motion-game-session";

function setup(overrides: Partial<MotionGameGateway> = {}) {
  const answers: { id: string; body: GamificationAnswerPatchIn }[] = [];
  let creates = 0;
  let time = 1000;
  const gateway: MotionGameGateway = {
    active: async () => null, session: async () => SESSION,
    start: async () => { creates++; return SESSION; },
    answer: async (id, body) => { answers.push({ id, body }); return ANSWER_RESULT; },
    ...overrides,
  };
  const game = createMotionGameSession(gateway, LESSON_SLUG, () => time);
  return { game, answers, creates: () => creates, advance: (ms: number) => { time += ms; } };
}

test("opening a page reads active session without creating a game; Play creates once", async () => {
  const { game, creates } = setup();
  await game.load();
  expect(game.getSnapshot().phase).toBe("idle");
  expect(creates()).toBe(0);
  await game.play();
  expect(creates()).toBe(1);
  expect(game.getSnapshot()).toMatchObject({ phase: "ready", question: QUESTION, startedAt: 1000 });
});

test("Play resumes an existing lesson session and preserves the question clock", async () => {
  const { game, creates, advance } = setup({ active: async () => SESSION });
  await game.load();
  expect(game.getSnapshot().startedAt).toBeNull();
  await game.play();
  advance(3000);
  await game.play();
  expect(game.getSnapshot().startedAt).toBe(1000);
  expect(creates()).toBe(0);
});

test("submits real IDs/elapsed time once and only advances after server grading", async () => {
  const { game, answers, advance } = setup();
  await game.play();
  game.next();
  expect(game.getSnapshot().question?.id).toBe(QUESTION.id);
  advance(1750);
  await Promise.all([game.submit("db-option-1"), game.submit("db-option-2")]);
  expect(answers).toEqual([{ id: SESSION.id, body: { question_id: QUESTION.id, option_id: "db-option-1", time_response: 1.75,
    activate_shield: false, activate_double_points: false } }]);
  expect(game.getSnapshot()).toMatchObject({ phase: "result", result: ANSWER_RESULT });
  game.next();
  expect(game.getSnapshot()).toMatchObject({ phase: "ready", question: NEXT_QUESTION, questionIndex: 1, result: null });
  expect(game.getSnapshot().session?.gamification?.points).toBe(123);
});

test("does not submit unknown option IDs or preview-only selections; timeout uses backend's empty option", async () => {
  const { game, answers, advance } = setup({ active: async () => SESSION });
  await game.load();
  await game.submit("db-option-1");
  await game.play();
  await game.submit("A");
  expect(answers).toHaveLength(0);
  advance(121_000);
  await game.submit("");
  expect(answers[0].body).toMatchObject({ option_id: "", time_response: 121 });
});

test("a lost response is reconciled with server state before any retry", async () => {
  let writes = 0;
  const { game } = setup({
    answer: async () => { writes++; throw new Error("Connection lost"); },
    session: async () => ({ ...SESSION, current_question_index: 1, current_question: NEXT_QUESTION, gamification: ANSWER_RESULT.updated_gamification }),
  });
  await game.play();
  await game.submit("db-option-1");
  expect(game.getSnapshot().phase).toBe("error");
  await game.retry(true);
  expect(writes).toBe(1);
  expect(game.getSnapshot()).toMatchObject({ phase: "ready", question: NEXT_QUESTION, questionIndex: 1 });
});

test("retry retains exact answer and elapsed time if the server did not commit", async () => {
  const payloads: GamificationAnswerPatchIn[] = [];
  const { game, advance } = setup({ answer: async (_id, body) => {
    payloads.push(body);
    if (payloads.length === 1) throw new Error("Temporary failure");
    return ANSWER_RESULT;
  } });
  await game.play();
  advance(2000);
  await game.submit("db-option-1");
  advance(10_000);
  await game.retry(true);
  expect(payloads).toHaveLength(2);
  expect(payloads[1]).toEqual(payloads[0]);
  expect(payloads[1].time_response).toBe(2);
  expect(game.getSnapshot().phase).toBe("result");
});

test("lost final response becomes complete without sending the final answer again", async () => {
  let writes = 0;
  const { game } = setup({ answer: async () => { writes++; throw new Error("Lost final response"); },
    session: async () => ({ ...SESSION, status: "COMPLETED", current_question: null, gamification: ANSWER_RESULT.updated_gamification }),
  });
  await game.play();
  await game.submit("db-option-1");
  await game.retry(true);
  expect(writes).toBe(1);
  expect(game.getSnapshot().phase).toBe("complete");
});

test("final result and replay use backend state; replay also respects another active session", async () => {
  const { game, creates } = setup({ active: async () => SESSION,
    answer: async () => ({ ...ANSWER_RESULT, is_game_over: true, next_question: null }),
  });
  await game.play();
  await game.submit("db-option-1");
  game.next();
  expect(game.getSnapshot().phase).toBe("complete");
  await game.restart();
  expect(game.getSnapshot().phase).toBe("ready");
  expect(creates()).toBe(0);
});

test("invalid question shape, wrong lesson and authentication failures never fall back to mock data", async () => {
  for (const invalid of [
    { ...SESSION, lesson_slug: "another-lesson" },
    { ...SESSION, current_question: { ...QUESTION, options: QUESTION.options?.slice(0, 3) } },
    { ...SESSION, current_question: { ...QUESTION, options: QUESTION.options?.map((o) => ({ ...o, id: "same" })) } },
  ]) {
    const { game, creates } = setup({ active: async () => invalid as GameSession });
    await game.play();
    expect(game.getSnapshot()).toMatchObject({ phase: "error", question: null });
    expect(creates()).toBe(0);
  }
  const { game } = setup({ active: async () => { throw Object.assign(new Error("Unauthorized"), { status: 401 }); } });
  await game.load();
  expect(game.getSnapshot().error).toContain("đăng nhập");
});

test("retrying a failed initial load in Play activates a recovered question", async () => {
  let failed = true;
  const { game } = setup({ active: async () => { if (failed) throw new Error("Unavailable"); return SESSION; } });
  await game.load();
  failed = false;
  await game.retry(true);
  expect(game.getSnapshot()).toMatchObject({ phase: "ready", startedAt: 1000 });
});

test("closing the application while checking active state cannot create a late session", async () => {
  let resolve!: (value: GameSession | null) => void;
  const pending = new Promise<GameSession | null>((done) => { resolve = done; });
  for (const method of ["play", "restart"] as const) {
    const { game, creates } = setup({ active: () => pending });
    const playing = game[method]();
    game.dispose();
    resolve(null);
    await playing;
    expect(creates()).toBe(0);
    expect(game.getSnapshot().session).toBeNull();
  }
});
