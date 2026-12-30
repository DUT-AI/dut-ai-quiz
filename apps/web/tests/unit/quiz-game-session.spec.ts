import { expect, test } from "@playwright/test";
import { createQuizGameSession } from "../../features/game/application/quiz-game-session";
import type { QuizGameGateway } from "../../features/game/contracts/quiz-game-gateway";
import { ANSWER_RESULT, LESSON_SLUG, SESSION } from "../../features/motion-quiz/tests/game-fixtures";

test("deferred clock waits for scene readiness on every new question", async () => {
  let time = 1000;
  const answers: unknown[] = [];
  const gateway: QuizGameGateway = {
    active: async () => SESSION, session: async () => SESSION, start: async () => SESSION,
    answer: async (_id, body) => { answers.push(body); return ANSWER_RESULT; },
  };
  const game = createQuizGameSession(gateway, LESSON_SLUG, () => time, { deferClock: true });
  await game.play();
  expect(game.getSnapshot().startedAt).toBeNull();
  await game.submit("db-option-1");
  expect(answers).toHaveLength(0);
  time = 7000; // Loading textures must not count as response time.
  game.beginQuestion();
  time = 8500;
  game.beginQuestion(); // Re-rendering cannot reset an already running clock.
  await game.submit("db-option-1");
  expect(answers).toEqual([expect.objectContaining({ time_response: 1.5 })]);
  game.next();
  expect(game.getSnapshot().startedAt).toBeNull();
  game.beginQuestion();
  expect(game.getSnapshot().startedAt).toBe(8500);
});

test("resuming the same question preserves a deferred clock once it has started", async () => {
  let time = 1000;
  const game = createQuizGameSession({
    active: async () => SESSION, session: async () => SESSION, start: async () => SESSION, answer: async () => ANSWER_RESULT,
  }, LESSON_SLUG, () => time, { deferClock: true });
  await game.play();
  game.beginQuestion();
  time = 9000;
  await game.play();
  expect(game.getSnapshot().startedAt).toBe(1000);
});
