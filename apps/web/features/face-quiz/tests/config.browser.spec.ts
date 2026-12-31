import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";
import { CONFIG_STORAGE_KEY, serializeConfig } from "../config/config-file";
import { defaultConfig } from "../config/recognition";

test("defaults, edits, JSON export/import and reset persist across reload", async ({ page }) => {
  await page.goto("/dev/face-quiz");
  const smile = page.getByRole("spinbutton", { name: "Ngưỡng vào smile", exact: true });
  await expect(smile).toHaveValue("0.6");
  await smile.fill("0.7");
  await expect(page.getByText("Đã lưu cấu hình trên trình duyệt này.", { exact: true })).toBeVisible();
  await page.reload();
  await expect(smile).toHaveValue("0.7");
  const downloaded = page.waitForEvent("download");
  await page.getByRole("button", { name: "Xuất cấu hình JSON" }).click();
  const download = await downloaded;
  const exported = await readFile((await download.path())!, "utf8");
  expect(JSON.parse(exported).config.thresholds.smile.enter).toBe(.7);
  await page.getByRole("button", { name: "Khôi phục mặc định" }).click();
  await expect(smile).toHaveValue("0.6");
  await page.getByLabel("Tệp cấu hình JSON", { exact: true }).setInputFiles({
    name: "test-config.json", mimeType: "application/json", buffer: Buffer.from(exported),
  });
  await expect(smile).toHaveValue("0.7");
  await page.reload();
  await expect(smile).toHaveValue("0.7");
  await page.getByLabel("Tệp cấu hình JSON", { exact: true }).setInputFiles({
    name: "invalid.json", mimeType: "application/json", buffer: Buffer.from('{"version":2}'),
  });
  await expect(page.locator("main").getByRole("alert")).toContainText("sai định dạng");
  await expect(smile).toHaveValue("0.7");
  await page.reload();
  await expect(smile).toHaveValue("0.7");
  await page.getByRole("button", { name: "Khôi phục mặc định" }).click();
  await page.reload();
  await expect(smile).toHaveValue("0.6");
});

test("corrupt stored config falls back safely and can be replaced", async ({ page }) => {
  await page.addInitScript(key => localStorage.setItem(key, "{broken"), CONFIG_STORAGE_KEY);
  await page.goto("/dev/face-quiz");
  await expect(page.getByText(/Không đọc được cấu hình đã lưu/)).toBeVisible();
  await expect(page.getByRole("spinbutton", { name: "Ngưỡng vào wink", exact: true })).toHaveValue("0.25");
  const config = defaultConfig();
  config.thresholds.wink.holdMs = 750;
  await page.getByLabel("Tệp cấu hình JSON", { exact: true }).setInputFiles({
    name: "recovery.json", mimeType: "application/json", buffer: Buffer.from(serializeConfig(config)),
  });
  await expect(page.getByRole("spinbutton", { name: "Giữ (ms) wink", exact: true })).toHaveValue("750");
  const stored = await page.evaluate(key => localStorage.getItem(key), CONFIG_STORAGE_KEY);
  expect(JSON.parse(stored!).config.thresholds.wink.holdMs).toBe(750);
});

test("blocked storage reports that settings are only applied in memory", async ({ page }) => {
  await page.addInitScript(() => {
    Storage.prototype.setItem = () => { throw new DOMException("Storage blocked", "SecurityError"); };
  });
  await page.goto("/dev/face-quiz");
  const smile = page.getByRole("spinbutton", { name: "Ngưỡng vào smile", exact: true });
  await smile.fill("0.7");
  await expect(smile).toHaveValue("0.7");
  await expect(page.getByText(/trình duyệt không cho lưu/)).toBeVisible();
});

test("reload upgrades old brow defaults once without replacing other settings", async ({ page }) => {
  await page.goto("/dev/face-quiz");
  const config = defaultConfig();
  config.thresholds.smile.enter = .72;
  config.thresholds.browRaise = { enter: .45, release: .35, holdMs: 900 };
  await page.evaluate(({ key, text }) => localStorage.setItem(key, text), {
    key: CONFIG_STORAGE_KEY, text: JSON.stringify({ format: "face-quiz-recognition", version: 1, config }),
  });
  await page.reload();
  const enter = page.getByRole("spinbutton", { name: "Ngưỡng vào browRaise", exact: true });
  const release = page.getByRole("spinbutton", { name: "Ngưỡng ra browRaise", exact: true });
  await expect(enter).toHaveValue("0.6");
  await expect(release).toHaveValue("0.5");
  await expect(page.getByRole("spinbutton", { name: "Ngưỡng vào smile", exact: true })).toHaveValue("0.72");
  for (const name of ["smile", "mouthOpen", "wink", "browRaise"]) {
    await expect(page.getByRole("spinbutton", { name: "Giữ (ms) " + name, exact: true })).toHaveValue("1000");
  }
  await release.fill("0.35");
  await enter.fill("0.45");
  await page.reload();
  await expect(enter).toHaveValue("0.45");
  await expect(release).toHaveValue("0.35");
});
