import { expect, test } from "@playwright/test";
import { createQuizTestSession, QUESTION_TIME_MS } from "../application/quiz-test-session";
import { QUIZ_QUESTIONS } from "../playground/quiz-questions";
import { EXPRESSIONS } from "../config/recognition";

function setup() {
  let time = 1000;
  const session = createQuizTestSession(QUIZ_QUESTIONS, () => time);
  return { session, advance: (ms: number) => { time += ms; }, now: () => time };
}
test("all eight questions grade exactly one answer", () => {
  const { session } = setup();
  session.start();
  for (const question of QUIZ_QUESTIONS) {
    const key = session.getSnapshot().turnKey;
    session.answer(key, question.correctOptionId);
    session.answer(key, question.correctOptionId);
    expect(session.getSnapshot().answers.at(-1)?.correct).toBe(true);
    session.next(key);
    session.next(key);
  }
  expect(session.getSnapshot().phase).toBe("complete");
  expect(session.getSnapshot().answers).toHaveLength(8);
});

test("each question shuffles once and keeps its mapping during ticks, pause and feedback", () => {
  let calls = 0;
  let value = 0;
  const session = createQuizTestSession(QUIZ_QUESTIONS, () => 1000, () => { calls++; return value; });
  session.start();
  const first = session.getSnapshot();
  expect([...first.expressionOrder].sort()).toEqual([...EXPRESSIONS].sort());
  expect(calls).toBe(3);
  session.tick();
  session.pause();
  session.resume();
  expect(session.getSnapshot().expressionOrder).toEqual(first.expressionOrder);
  session.answerExpression(first.turnKey, first.expressionOrder[0]);
  expect(session.getSnapshot().answers[0]).toMatchObject({ optionId: "q1-a", correct: true, expression: first.expressionOrder[0] });
  expect(session.getSnapshot().expressionOrder).toEqual(first.expressionOrder);
  value = .99;
  session.next(first.turnKey);
  expect(calls).toBe(6);
  expect(session.getSnapshot().expressionOrder).not.toEqual(first.expressionOrder);
  session.answerExpression(first.turnKey, first.expressionOrder[0]);
  expect(session.getSnapshot().answers).toHaveLength(1);
  session.start();
  expect(calls).toBe(9);
});

test("all 24 permutations map each expression to its actual option ID", () => {
  const orders = new Set<string>();
  for (let i = 0; i < 4; i++) {
    for (let j = 0; j < 3; j++) {
      for (let k = 0; k < 2; k++) {
        for (let position = 0; position < 4; position++) {
          const randomValues = [i / 4, j / 3, k / 2];
          const session = createQuizTestSession(QUIZ_QUESTIONS, () => 1000, () => randomValues.shift()!);
          session.start();
          const { expressionOrder, turnKey } = session.getSnapshot();
          orders.add(expressionOrder.join(","));
          session.answerExpression(turnKey, expressionOrder[position]);
          expect(session.getSnapshot().answers[0].optionId).toBe(QUIZ_QUESTIONS[0].options[position].id);
        }
      }
    }
  }
  expect(orders.size).toBe(24);
});
test("invalid options, stale turns and frames before resume cannot select answers", () => {
  const { session, advance, now } = setup();
  session.start();
  const key = session.getSnapshot().turnKey;
  session.answer(key, "invalid");
  session.answer("old-turn", "q1-a");
  expect(session.getSnapshot().answers).toHaveLength(0);
  session.pause();
  session.answer(key, "q1-a");
  advance(1000);
  session.resume();
  session.answer(key, "q1-a", now() - 1);
  expect(session.getSnapshot().answers).toHaveLength(0);
  session.answer(key, "q1-b");
  expect(session.getSnapshot().answers[0].correct).toBe(false);
});
for (const offset of [-1, 0, 1]) {
  test(`confirmation at deadline offset ${offset} is handled once`, () => {
    const { session, advance } = setup();
    session.start();
    advance(QUESTION_TIME_MS + offset);
    session.answer(session.getSnapshot().turnKey, "q1-a");
    session.tick();
    expect(session.getSnapshot().answers).toHaveLength(1);
    expect(session.getSnapshot().answers[0].optionId).toBe(offset < 0 ? "q1-a" : null);
  });
}
test("pausing preserves exact remaining time and timeout records a wrong answer", () => {
  const { session, advance } = setup();
  session.start();
  advance(2000);
  session.pause();
  expect(session.getSnapshot().remainingMs).toBe(28000);
  advance(90000);
  session.tick();
  expect(session.getSnapshot().remainingMs).toBe(28000);
  session.resume();
  advance(28000);
  session.tick();
  expect(session.getSnapshot().answers[0]).toMatchObject({ correct: false, optionId: null, elapsedMs: 30000 });
});
test("feedback can pause, resume, next, and restart without stale events", () => {
  const { session, advance } = setup();
  session.start();
  const key = session.getSnapshot().turnKey;
  session.answer(key, "q1-a");
  session.pause();
  session.next(key);
  expect(session.getSnapshot().questionIndex).toBe(0);
  advance(5000);
  session.resume();
  session.next(key);
  expect(session.getSnapshot().questionIndex).toBe(1);
  session.start();
  expect(session.getSnapshot().answers).toHaveLength(0);
  session.answer(key, "q1-a");
  expect(session.getSnapshot().answers).toHaveLength(0);
});
test("sample question bank balances A B C D and rejects malformed banks", () => {
  expect([0, 1, 2, 3].map(index => QUIZ_QUESTIONS.filter(question =>
    question.options[index].id === question.correctOptionId).length)).toEqual([2, 2, 2, 2]);
  expect(() => createQuizTestSession([])).toThrow();
  expect(() => createQuizTestSession([{ ...QUIZ_QUESTIONS[0], correctOptionId: "missing" }])).toThrow();
});
