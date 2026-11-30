import { test, expect, type Page } from "@playwright/test";
import { ANSWER_RESULT, QUESTION, SESSION } from "./game-fixtures";
import { installGameApi } from "./game-api-fixture";

async function openPlay(page: Page) {
  await page.goto("/motion-preview");
  await page.getByRole("button", { name: "Play", exact: true }).click();
  const dialog = page.getByRole("dialog", { name: "Game vui", exact: true });
  await expect(dialog.getByRole("button", { name: "Bật camera", exact: true })).toBeEnabled();
  return dialog;
}

test("real API IDs drive questions, submission, server score, final result and replay", async ({ page }, testInfo) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  const api = await installGameApi(page, { results: [ANSWER_RESULT, { ...ANSWER_RESULT, is_correct: false, points_gained: 0, is_game_over: true, next_question: null,
    updated_gamification: { ...ANSWER_RESULT.updated_gamification, lives: 2, last_question_index: 2 } }] });
  await page.goto("/motion-preview");
  await expect(page.getByText("Sẵn sàng vận động?", { exact: true })).toBeVisible();
  expect(api.starts).toHaveLength(0);
  await page.getByRole("button", { name: "Play", exact: true }).click();
  const dialog = page.getByRole("dialog", { name: "Game vui", exact: true });
  await expect(dialog.locator("#motion-question-title")).toContainText("Câu hỏi từ API: Python là gì?");
  await page.screenshot({ path: testInfo.outputPath("game-api-question.png") });
  expect(api.starts).toEqual([{ lesson_slug: SESSION.lesson_slug }]);
  await expect(dialog.getByRole("button", { name: "Câu tiếp theo", exact: true })).toHaveCount(0);
  await dialog.getByRole("button", { name: /Ngôn ngữ lập trình/ }).click();
  await dialog.getByRole("button", { name: "Xác nhận đáp án", exact: true }).click();
  await expect(dialog.getByText("Chính xác! +123 điểm. Đáp án đã được lưu.", { exact: true })).toBeVisible();
  expect(api.answers).toHaveLength(1);
  expect(api.answers[0]).toMatchObject({ question_id: QUESTION.id, option_id: "db-option-1", activate_shield: false, activate_double_points: false });
  expect(api.answers[0].time_response).toBeGreaterThanOrEqual(0);
  await expect(dialog.getByRole("button", { name: /Ngôn ngữ lập trình/ })).toBeDisabled();
  await dialog.getByRole("button", { name: "Câu tiếp theo", exact: true }).click();
  await expect(dialog.locator("#motion-question-title")).toContainText("Câu tiếp theo từ API");
  await expect(dialog.getByLabel("Trạng thái phiên chơi")).toContainText("123 điểm");
  await expect(dialog.getByRole("button", { name: "Xác nhận đáp án", exact: true })).toBeDisabled();
  await dialog.getByRole("button", { name: /Hệ điều hành/ }).click();
  await dialog.getByRole("button", { name: "Xác nhận đáp án", exact: true }).click();
  await expect(dialog.getByText("Chưa chính xác. +0 điểm. Đáp án đã được lưu.", { exact: true })).toBeVisible();
  await dialog.getByRole("button", { name: "Xem kết quả", exact: true }).click();
  await expect(dialog.getByRole("heading", { name: "Đã kết thúc phiên chơi" })).toBeVisible();
  await page.screenshot({ path: testInfo.outputPath("game-api-result.png") });
  await dialog.getByRole("button", { name: "Chơi lại", exact: true }).click();
  await expect(dialog.locator("#motion-question-title")).toContainText("Câu hỏi từ API");
  expect(api.starts).toHaveLength(2);
  expect(errors).toEqual([]);
});

test("active session resumes without POST and closing/reopening preserves it", async ({ page }) => {
  const api = await installGameApi(page, { active: SESSION });
  const dialog = await openPlay(page);
  expect(api.starts).toHaveLength(0);
  await dialog.getByRole("button", { name: "Thoát màn hình chơi", exact: true }).click();
  await page.getByRole("button", { name: "Play", exact: true }).click();
  await expect(dialog.locator("#motion-question-title")).toContainText("Câu hỏi từ API");
  expect(api.starts).toHaveLength(0);
});

for (const failure of ["before", "after"] as const) {
  test(`answer network failure ${failure} commit reconciles before retrying`, async ({ page }) => {
    const api = await installGameApi(page, { failAnswerOnce: failure });
    const dialog = await openPlay(page);
    await dialog.getByRole("button", { name: /Ngôn ngữ lập trình/ }).click();
    await dialog.getByRole("button", { name: "Xác nhận đáp án", exact: true }).click();
    await expect(dialog.getByRole("alert")).toBeVisible();
    await dialog.getByRole("button", { name: "Thử tải lại", exact: true }).click();
    if (failure === "after") {
      await expect(dialog.locator("#motion-question-title")).toContainText("Câu tiếp theo từ API");
      expect(api.answers).toHaveLength(1);
    } else {
      await expect(dialog.getByText("Chính xác! +123 điểm. Đáp án đã được lưu.", { exact: true })).toBeVisible();
      expect(api.answers).toHaveLength(2);
      expect(api.answers[1]).toEqual(api.answers[0]);
    }
    expect(api.sessionReads).toBe(1);
  });
}

test("an empty lesson shows the server error and never displays sample questions", async ({ page }) => {
  await installGameApi(page, { startError: "Bài học chưa có câu hỏi GAME." });
  await page.goto("/motion-preview");
  await page.getByRole("button", { name: "Play", exact: true }).click();
  const dialog = page.getByRole("dialog", { name: "Game vui", exact: true });
  await expect(dialog.getByRole("alert")).toContainText("Bài học chưa có câu hỏi GAME.");
  await expect(dialog.locator("#motion-question-title")).toHaveCount(0);
  await expect(dialog.getByRole("button", { name: "Bật camera", exact: true })).toBeDisabled();
});

test("expired authentication cannot create a session or reveal mock questions", async ({ page }) => {
  const api = await installGameApi(page, { activeError: 401 });
  await page.goto("/motion-preview");
  await expect(page.getByRole("alert").filter({ hasText: "đăng nhập" })).toBeVisible();
  expect(api.starts).toHaveLength(0);
  await expect(page.locator("#motion-question-title")).toHaveCount(0);
});

test("question timeout sends one empty answer with elapsed time to the backend", async ({ page }) => {
  const api = await installGameApi(page, { active: { ...SESSION, current_question: { ...QUESTION, time_limit: 1 } },
    results: [{ ...ANSWER_RESULT, is_correct: false, points_gained: 0 }] });
  const dialog = await openPlay(page);
  await expect(dialog.getByText("Đã hết thời gian. +0 điểm. Đáp án đã được lưu.", { exact: true })).toBeVisible();
  expect(api.answers).toHaveLength(1);
  expect(api.answers[0]).toMatchObject({ question_id: QUESTION.id, option_id: "" });
  expect(api.answers[0].time_response).toBeGreaterThanOrEqual(1);
});
