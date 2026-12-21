import { defineConfig } from "@playwright/test";
import { tmpdir } from "node:os";
import { join } from "node:path";

// Unit tests chạy trong Node (không cần browser), giống playwright.motion.config.ts.
export default defineConfig({
  testDir: "./tests/unit",
  testMatch: "**/*.spec.ts",
  outputDir: join(tmpdir(), "dut-web-unit-results"),
  workers: 1,
  reporter: "list",
});
