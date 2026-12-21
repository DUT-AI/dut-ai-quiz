import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";

// Component/hook tests chạy bằng Vitest + jsdom.
// Unit test thuần Node vẫn dùng Playwright: npm run test:unit
export default defineConfig({
  // Next.js để jsx: "preserve" trong tsconfig; Vite 8 (Oxc) cần ép transform JSX.
  oxc: {
    jsx: {
      runtime: "automatic",
      importSource: "react",
    },
  },
  resolve: {
    alias: {
      "@": fileURLToPath(new URL(".", import.meta.url)),
    },
  },
  test: {
    environment: "jsdom",
    include: ["tests/react/**/*.test.{ts,tsx}"],
    setupFiles: ["tests/react/setup.ts"],
  },
});
