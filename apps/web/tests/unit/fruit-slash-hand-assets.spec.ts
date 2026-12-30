import { expect, test } from "@playwright/test";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { HAND_MODEL_BYTES, HAND_MODEL_PATH, HAND_MODEL_SHA256 } from "../../features/fruit-slash/cv/hand-model";

test("local Hand Landmarker model matches its recorded provenance", () => {
  const bytes = readFileSync(join(process.cwd(), "public", HAND_MODEL_PATH));
  expect(bytes.byteLength).toBe(HAND_MODEL_BYTES);
  expect(createHash("sha256").update(bytes).digest("hex")).toBe(HAND_MODEL_SHA256);
});
