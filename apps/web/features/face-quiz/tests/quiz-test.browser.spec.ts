import { expect, test } from "@playwright/test";
import { EXPRESSION_EMOJIS, EXPRESSION_LABELS, type Expression } from "../config/recognition";

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    const state = window as unknown as { gesture: string };
    state.gesture = "neutral";
    class FakeWorker {
      onmessage: ((event: { data: unknown }) => void) | null = null;
      onerror = null;
      onmessageerror = null;
      stopped = false;
      terminate() { this.stopped = true; }
      postMessage(message: { type: string; bitmap?: ImageBitmap; capturedAt?: number }) {
        let response: unknown;
        if (message.type === "init") response = { type: "ready" };
        else {
          message.bitmap?.close();
          const smile = state.gesture === "smile" ? 1 : 0;
          const brow = state.gesture === "browRaise" ? 1 : 0;
          const scores = {
            mouthSmileLeft: smile, mouthSmileRight: smile, cheekSquintLeft: smile, cheekSquintRight: smile,
            mouthPucker: 0, jawOpen: state.gesture === "mouthOpen" ? 1 : 0, mouthFunnel: 0,
            eyeBlinkLeft: state.gesture === "wink" ? 1 : 0, eyeBlinkRight: 0,
            browInnerUp: brow, browOuterUpLeft: brow, browOuterUpRight: brow,
          };
          response = { type: "result", frame: { faces: 1, scores, capturedAt: message.capturedAt, inferenceMs: 1 } };
        }
        setTimeout(() => { if (!this.stopped) this.onmessage?.({ data: response }); }, 5);
      }
    }
    window.Worker = FakeWorker as unknown as typeof Worker;
  });
});

test("gestures follow each question's displayed mapping and complete an eight-question local quiz", async ({ page }) => {
  const gameRequests: string[] = [];
  page.on("request", request => { if (request.url().includes("/api/v1/game/")) gameRequests.push(request.url()); });
  await page.goto("/dev/face-quiz");
  await page.getByRole("button", { name: "Bật camera", exact: true }).click();
  await expect(page.getByRole("button", { name: "Tắt camera", exact: true })).toBeVisible();
  await page.getByRole("tab", { name: "Quiz Test", exact: true }).click();
  await page.getByRole("button", { name: "Bắt đầu Quiz Test" }).click();
  for (let index = 0; index < 8; index++) {
    await page.evaluate(() => { (window as unknown as { gesture: string }).gesture = "neutral"; });
    await expect(page.getByTestId("quiz-question-number")).toHaveText(`Câu ${index + 1}/8`);
    await expect(page.getByTestId("quiz-feedback")).toHaveText("Sẵn sàng nhận biểu cảm.");
    const expression = await page.locator('[data-option-index="' + (index % 4) + '"]').getAttribute("data-expression");
    const card = page.getByTestId("quiz-option-" + expression);
    await expect(card.getByRole("img", { name: EXPRESSION_LABELS[expression as Expression], exact: true }))
      .toHaveText(EXPRESSION_EMOJIS[expression as Expression]);
    await expect(card.getByText(EXPRESSION_LABELS[expression as Expression], { exact: true })).toHaveCount(0);
    await page.evaluate(value => { (window as unknown as { gesture: string }).gesture = value!; }, expression);
    await expect(page.getByTestId("quiz-feedback")).toHaveText("Chính xác! +1 điểm.");
    await expect(page.getByTestId("quiz-option-" + expression)).toContainText("Bạn đã chọn");
    // Keep holding across the automatic transition. It must not answer the next question.
    if (index === 0) {
      await expect(page.getByTestId("quiz-question-number")).toHaveText("Câu 2/8");
      await page.waitForTimeout(1300);
      await expect(page.getByTestId("quiz-feedback")).toHaveText("Thả lỏng khuôn mặt để bắt đầu.");
    }
  }
  await expect(page.getByRole("heading", { name: "Tổng kết Quiz Test" })).toBeVisible();
  await expect(page.getByText("Điểm 8/8 · Đúng 8 · Sai/hết giờ 0", { exact: true })).toBeVisible();
  expect(gameRequests).toEqual([]);
  await page.getByRole("button", { name: "Chơi lại", exact: true }).click();
  await expect(page.getByTestId("quiz-question-number")).toHaveText("Câu 1/8");
});

test("switching tabs pauses time, resume re-arms, and camera stop pauses the quiz", async ({ page }) => {
  await page.goto("/dev/face-quiz");
  await page.getByRole("button", { name: "Bật camera", exact: true }).click();
  await expect(page.getByRole("button", { name: "Tắt camera", exact: true })).toBeVisible();
  await page.getByRole("tab", { name: "Quiz Test", exact: true }).click();
  await page.getByRole("button", { name: "Bắt đầu Quiz Test" }).click();
  await expect(page.getByTestId("quiz-feedback")).toHaveText("Sẵn sàng nhận biểu cảm.");
  await page.getByRole("button", { name: "Tạm dừng", exact: true }).click();
  const remaining = await page.getByRole("timer").textContent();
  await page.getByRole("tab", { name: "Recognition", exact: true }).click();
  await page.waitForTimeout(1100);
  await page.getByRole("tab", { name: "Quiz Test", exact: true }).click();
  await expect(page.getByRole("timer")).toHaveText(remaining!);
  const wrongExpression = await page.locator('[data-option-index="2"]').getAttribute("data-expression");
  await page.evaluate(value => { (window as unknown as { gesture: string }).gesture = value!; }, wrongExpression);
  await page.getByRole("button", { name: "Tiếp tục", exact: true }).click();
  await page.waitForTimeout(1300);
  await expect(page.getByTestId("quiz-feedback")).toHaveText("Thả lỏng khuôn mặt để bắt đầu.");
  await page.evaluate(() => { (window as unknown as { gesture: string }).gesture = "neutral"; });
  await expect(page.getByTestId("quiz-feedback")).toHaveText("Sẵn sàng nhận biểu cảm.");
  await page.evaluate(value => { (window as unknown as { gesture: string }).gesture = value!; }, wrongExpression);
  await expect(page.getByTestId("quiz-feedback")).toHaveText("Chưa chính xác. Hãy xem đáp án đúng.");
  await page.getByRole("button", { name: "Tắt camera", exact: true }).click();
  await expect(page.getByRole("button", { name: "Tiếp tục", exact: true })).toBeDisabled();
  await page.waitForTimeout(2200);
  await expect(page.getByTestId("quiz-question-number")).toHaveText("Câu 1/8");
});
