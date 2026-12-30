import { expect, test } from "@playwright/test";
import { createDemoGateway, DEMO_LESSON_SLUG } from "../../features/fruit-slash/demo/demo-gateway";

test("offline gateway grades each color's actual ID once and starts a fresh replay", async () => {
  const gateway = createDemoGateway();
  expect(await gateway.active(DEMO_LESSON_SLUG)).toBeNull();
  const session = await gateway.start(DEMO_LESSON_SLUG);
  const payload = { question_id: session.current_question!.id, option_id: session.current_question!.options![0].id,
    time_response: 2, activate_shield: false, activate_double_points: false };
  const first = await gateway.answer(session.id, payload);
  expect(first.is_correct).toBe(true);
  expect(first.updated_gamification.points).toBe(10);
  expect(await gateway.answer(session.id, payload)).toEqual(first);
  expect((await gateway.session(session.id)).gamification?.points).toBe(10);

  let result = first;
  for (let index = 1; index < session.question_limit; index++) {
    result = await gateway.answer(session.id, { ...payload, question_id: result.next_question!.id, option_id: "", time_response: 30 });
  }
  expect(result.is_game_over).toBe(true);
  expect(await gateway.active(DEMO_LESSON_SLUG)).toBeNull();
  const replay = await gateway.start(DEMO_LESSON_SLUG);
  expect(replay.id).not.toBe(session.id);
  expect(replay.gamification?.points).toBe(0);
  expect(replay.current_question_index).toBe(0);
});

test("demo answer IDs and expired answers cannot be mistaken for a correct live turn", async () => {
  const gateway = createDemoGateway();
  const session = await gateway.start(DEMO_LESSON_SLUG);
  const payload = { question_id: session.current_question!.id, option_id: "unknown", time_response: 1,
    activate_shield: false, activate_double_points: false };
  await expect(gateway.answer(session.id, payload)).rejects.toThrow();
  const late = await gateway.answer(session.id, { ...payload, option_id: session.current_question!.options![0].id, time_response: 31 });
  expect(late.is_correct).toBe(false);
  expect(late.updated_gamification.points).toBe(0);
});
