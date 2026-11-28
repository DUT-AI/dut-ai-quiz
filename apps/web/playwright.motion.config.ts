import { defineConfig } from "@playwright/test";
import { tmpdir } from "node:os";
import { join } from "node:path";

export default defineConfig({
  testDir: "./features/motion-quiz",
  testMatch: "**/*.spec.ts",
  testIgnore: "**/*.browser.spec.ts",
  outputDir: join(tmpdir(), "dut-motion-unit-results"),
  workers: 1,
  reporter: "list",
});
