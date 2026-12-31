import { expect, test } from "@playwright/test";

test("live recognition confirms once, rearms after tab/config changes and clears on stale input", async ({ page }) => {
  await page.addInitScript(() => {
    const state = window as unknown as { gesture: string; stalled: boolean };
    state.gesture = "neutral";
    state.stalled = false;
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
          if (state.stalled) return;
          const scores: Record<string, number> = {
            mouthSmileLeft: 0, mouthSmileRight: 0, cheekSquintLeft: 0, cheekSquintRight: 0,
            mouthPucker: 0, jawOpen: 0, mouthFunnel: 0, eyeBlinkLeft: state.gesture === "wink" ? 1 : 0,
            eyeBlinkRight: 0, browInnerUp: 0, browOuterUpLeft: 0, browOuterUpRight: 0,
          };
          response = { type: "result", frame: { faces: 1, scores, capturedAt: message.capturedAt, inferenceMs: 1 } };
        }
        setTimeout(() => { if (!this.stopped) this.onmessage?.({ data: response }); }, 5);
      }
    }
    window.Worker = FakeWorker as unknown as typeof Worker;
  });
  await page.goto("/dev/face-quiz");
  await page.getByRole("button", { name: "Bật camera", exact: true }).click();
  await expect(page.getByText("Sẵn sàng nhận biểu cảm.", { exact: true })).toBeVisible();
  await page.evaluate(() => { (window as unknown as { gesture: string }).gesture = "wink"; });
  await expect(page.getByText("Đã xác nhận. Thả lỏng để thử tiếp.", { exact: true })).toBeVisible();
  await expect(page.locator("ol li")).toHaveCount(1);
  await page.waitForTimeout(700);
  await expect(page.locator("ol li")).toHaveCount(1);
  await page.getByRole("tab", { name: "Quiz Test", exact: true }).click();
  await page.getByRole("tab", { name: "Recognition", exact: true }).click();
  await expect(page.getByText("Thả lỏng khuôn mặt để bắt đầu.", { exact: true })).toBeVisible();
  await page.getByRole("spinbutton", { name: "Giữ (ms) wink", exact: true }).fill("700");
  await expect(page.locator("ol li")).toHaveCount(1);
  await page.evaluate(() => { (window as unknown as { gesture: string }).gesture = "neutral"; });
  await expect(page.getByText("Sẵn sàng nhận biểu cảm.", { exact: true })).toBeVisible();
  await page.evaluate(() => { (window as unknown as { gesture: string }).gesture = "wink"; });
  await expect(page.locator("ol li")).toHaveCount(2);
  await page.evaluate(() => { (window as unknown as { stalled: boolean }).stalled = true; });
  await expect(page.getByText("Mất tín hiệu mới. Hãy thả lỏng và thử lại.", { exact: true })).toBeVisible();
  await expect(page.getByRole("progressbar", { name: "Tiến độ giữ biểu cảm" })).toHaveAttribute("value", "0");
  await page.getByRole("button", { name: "Tắt camera", exact: true }).click();
});
