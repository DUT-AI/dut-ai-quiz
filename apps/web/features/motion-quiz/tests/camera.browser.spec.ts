import { test, expect } from "@playwright/test";
import { installGameApi } from "./game-api-fixture";

test.beforeEach(async ({ page }) => {
  // Exercise real local model/WASM; HTTP fixtures never write to the real API.
  await installGameApi(page);
  await page.addInitScript(() => {
    const target = window as unknown as { motionTestStreams: MediaStream[] };
    target.motionTestStreams = [];
    const acquire = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
    navigator.mediaDevices.getUserMedia = async (constraints) => {
      const stream = await acquire(constraints);
      target.motionTestStreams.push(stream);
      return stream;
    };
  });
});

test("real model performs inference and camera is released on stop/exit", async ({ page }, testInfo) => {
  const errors: string[] = [];
  const assetUrls: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("request", (request) => { if (request.url().includes("/mediapipe/")) assetUrls.push(request.url()); });
  await page.goto("/motion-preview");
  await expect(page.getByRole("button", { name: "Play", exact: true })).toBeVisible();
  expect(await page.evaluate(() => (window as unknown as { motionTestStreams: MediaStream[] }).motionTestStreams.length)).toBe(0);
  expect(assetUrls).toHaveLength(0);
  await page.getByRole("button", { name: "Play", exact: true }).click();
  const dialog = page.getByRole("dialog", { name: "Game vui", exact: true });
  await dialog.getByRole("button", { name: "Bật camera", exact: true }).click();
  // Fake camera images contain no person: 'looking' proves an inference frame arrived.
  await expect(dialog.getByRole("status").filter({ hasText: "Đang tìm người" })).toBeVisible({ timeout: 60_000 });
  await expect(dialog.getByRole("button", { name: "Tắt camera", exact: true })).toBeVisible();
  expect(await dialog.locator("video").evaluate((video) => video instanceof HTMLVideoElement && video.readyState >= 2 && video.videoWidth > 0)).toBe(true);
  expect(assetUrls.some((url) => url.endsWith("pose_landmarker_lite.task"))).toBe(true);
  expect(assetUrls.some((url) => url.endsWith(".wasm"))).toBe(true);
  expect(assetUrls.every((url) => new URL(url).origin === new URL(page.url()).origin)).toBe(true);
  await page.screenshot({ path: testInfo.outputPath("camera-live.png") });
  expect(await page.evaluate(() => (window as unknown as { motionTestStreams: MediaStream[] }).motionTestStreams.length)).toBe(1);
  await dialog.getByRole("button", { name: "Tắt camera", exact: true }).click();
  await expect.poll(() => page.evaluate(() => (window as unknown as { motionTestStreams: MediaStream[] }).motionTestStreams.every((stream) => stream.getTracks().every((track) => track.readyState === "ended")))).toBe(true);
  await dialog.getByRole("button", { name: "Bật camera", exact: true }).click();
  await expect(dialog.getByRole("button", { name: "Tắt camera", exact: true })).toBeVisible();
  await dialog.getByRole("button", { name: "Thoát màn hình chơi", exact: true }).click();
  await expect(dialog).not.toBeVisible();
  await expect.poll(() => page.evaluate(() => (window as unknown as { motionTestStreams: MediaStream[] }).motionTestStreams.every((stream) => stream.getTracks().every((track) => track.readyState === "ended")))).toBe(true);
  expect(errors).toEqual([]);
});

test("denied permission supports retry and hiding the tab stops the camera", async ({ page }) => {
  await page.addInitScript(() => {
    const acquire = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
    let denied = false;
    navigator.mediaDevices.getUserMedia = async (constraints) => {
      if (!denied) { denied = true; throw new DOMException("Denied for browser test", "NotAllowedError"); }
      return acquire(constraints);
    };
  });
  await page.goto("/motion-preview");
  await page.getByRole("button", { name: "Play", exact: true }).click();
  const dialog = page.getByRole("dialog", { name: "Game vui", exact: true });
  await dialog.getByRole("button", { name: "Bật camera", exact: true }).click();
  await expect(dialog.getByRole("alert")).toContainText("cho phép", { timeout: 60_000 });
  await dialog.getByRole("button", { name: "Thử lại camera", exact: true }).click();
  await expect(dialog.getByRole("button", { name: "Tắt camera", exact: true })).toBeVisible({ timeout: 60_000 });
  await page.evaluate(() => {
    Object.defineProperty(document, "hidden", { configurable: true, value: true });
    document.dispatchEvent(new Event("visibilitychange"));
  });
  await expect(dialog.getByRole("button", { name: "Bật camera", exact: true })).toBeVisible();
  expect(await page.evaluate(() => (window as unknown as { motionTestStreams: MediaStream[] }).motionTestStreams.every((stream) => stream.getTracks().every((track) => track.readyState === "ended")))).toBe(true);
});

test("leaving Play during a model download never acquires the camera afterwards", async ({ page }) => {
  let release!: () => void;
  const paused = new Promise<void>((resolve) => { release = resolve; });
  let requested!: () => void;
  const modelRequested = new Promise<void>((resolve) => { requested = resolve; });
  await page.route("**/pose_landmarker_lite.task", async (route) => {
    requested();
    await paused;
    await route.continue();
  });
  await page.goto("/motion-preview");
  await page.getByRole("button", { name: "Play", exact: true }).click();
  const dialog = page.getByRole("dialog", { name: "Game vui", exact: true });
  await dialog.getByRole("button", { name: "Bật camera", exact: true }).click();
  await modelRequested;
  await dialog.getByRole("button", { name: "Thoát màn hình chơi", exact: true }).click();
  release();
  await expect(dialog).not.toBeVisible();
  await page.waitForTimeout(1500);
  expect(await page.evaluate(() => (window as unknown as { motionTestStreams: MediaStream[] }).motionTestStreams.length)).toBe(0);
});
