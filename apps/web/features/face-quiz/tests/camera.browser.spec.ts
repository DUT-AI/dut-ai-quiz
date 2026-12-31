import { expect, test } from "@playwright/test";

test("camera runs in Worker, shares the preview across tabs and releases tracks", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", error => errors.push(error.message));
  await page.goto("/dev/face-quiz");
  await page.getByRole("button", { name: "Bật camera", exact: true }).click();
  await expect(page.getByRole("button", { name: "Tắt camera", exact: true })).toBeVisible({ timeout: 60000 });
  await expect(page.getByRole("status")).toHaveText(/Chưa thấy khuôn mặt|Đã theo dõi|Chỉ để một người/, { timeout: 20000 });
  await page.getByRole("tab", { name: "Quiz Test", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Quiz Test", exact: true })).toBeVisible();
  expect(await page.locator("video").evaluate((video: HTMLVideoElement) =>
    (video.srcObject as MediaStream).getVideoTracks()[0].readyState)).toBe("live");
  await page.getByRole("tab", { name: "Recognition", exact: true }).click();
  await page.getByRole("button", { name: "Tắt camera", exact: true }).click();
  expect(await page.locator("video").evaluate((video: HTMLVideoElement) => video.srcObject)).toBeNull();
  expect(errors).toEqual([]);
});

test("a stream granted after cancellation is stopped", async ({ page }) => {
  await page.addInitScript(() => {
    const acquire = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
    navigator.mediaDevices.getUserMedia = async constraints => {
      const stream = await acquire(constraints);
      (window as unknown as { lateStream: MediaStream }).lateStream = stream;
      await new Promise(resolve => setTimeout(resolve, 2000));
      return stream;
    };
  });
  await page.goto("/dev/face-quiz");
  await page.getByRole("button", { name: "Bật camera", exact: true }).click();
  await page.waitForFunction(() => Boolean((window as unknown as { lateStream?: MediaStream }).lateStream));
  await page.getByRole("button", { name: "Hủy khởi động" }).click();
  await expect.poll(() => page.evaluate(() =>
    (window as unknown as { lateStream: MediaStream }).lateStream.getTracks().every(track => track.readyState === "ended"))).toBe(true);
});
