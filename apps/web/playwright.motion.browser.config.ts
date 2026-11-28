import { defineConfig } from "@playwright/test";
import { tmpdir } from "node:os";
import { join } from "node:path";

export default defineConfig({
  testDir: "./features/motion-quiz/tests",
  testMatch: "**/*.browser.spec.ts",
  outputDir: join(tmpdir(), "dut-motion-browser-results"),
  workers: 1,
  timeout: 90_000,
  expect: { timeout: 30_000 },
  use: {
    baseURL: process.env.MOTION_TEST_BASE_URL || "http://localhost:3000",
    viewport: { width: 1440, height: 900 },
    headless: true,
    launchOptions: { args: ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"] },
    trace: "retain-on-failure",
  },
});
