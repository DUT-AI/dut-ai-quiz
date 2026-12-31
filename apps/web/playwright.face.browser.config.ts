import { defineConfig } from "@playwright/test";
import { tmpdir } from "node:os";
import { join } from "node:path";

export default defineConfig({
  testDir: "./features/face-quiz/tests",
  testMatch: "**/*.browser.spec.ts",
  outputDir: join(tmpdir(), "dut-face-browser-results"),
  workers: 1,
  timeout: 90000,
  use: {
    baseURL: process.env.FACE_TEST_BASE_URL || "http://localhost:3000",
    channel: "chrome",
    headless: true,
    launchOptions: { args: ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"] },
  },
});
