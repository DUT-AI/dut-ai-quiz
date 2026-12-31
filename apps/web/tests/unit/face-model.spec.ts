import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { resolve } from "node:path";

test("Face Landmarker is the verified float16 v1 model", () => {
  const model = readFileSync(resolve(__dirname, "../../public/mediapipe/models/face_landmarker.task"));
  expect(model.byteLength).toBe(3758596);
  expect(createHash("sha256").update(model).digest("hex")).toBe("64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff");
});
