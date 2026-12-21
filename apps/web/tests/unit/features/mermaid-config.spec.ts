import { test, expect } from "@playwright/test";
import { getMermaidConfig } from "../../../features/lessons/utils/mermaid-config";

test.describe("getMermaidConfig (security)", () => {
  test("luôn dùng securityLevel strict để SVG Mermaid không render HTML/JS thô", () => {
    expect(getMermaidConfig(false).securityLevel).toBe("strict");
    expect(getMermaidConfig(true).securityLevel).toBe("strict");
  });

  test("startOnLoad tắt và theme đổi theo dark mode", () => {
    expect(getMermaidConfig(false).startOnLoad).toBe(false);
    expect(getMermaidConfig(false).theme).toBe("neutral");
    expect(getMermaidConfig(true).theme).toBe("dark");
  });
});
