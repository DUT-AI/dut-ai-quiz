import { z } from "zod";
import { validateConfig, type RecognitionConfig } from "./recognition";

export const CONFIG_STORAGE_KEY = "face-quiz.recognition.v1";
export const MAX_CONFIG_BYTES = 64 * 1024;
const thresholds = z.object({
  enter: z.number(), release: z.number(), holdMs: z.number(),
}).strict();
const configSchema = z.object({
  thresholds: z.object({
    smile: thresholds, mouthOpen: thresholds, wink: thresholds, browRaise: thresholds,
  }).strict(),
  weights: z.object({
    smile: z.number(), cheek: z.number(), puckerPenalty: z.number(),
    jaw: z.number(), funnel: z.number(), smilePenalty: z.number(), innerBrow: z.number(),
  }).strict(),
  alpha: z.number(), margin: z.number(), neutralMs: z.number(), maxGapMs: z.number(),
}).strict();
const fileSchema = z.object({
  format: z.literal("face-quiz-recognition"),
  version: z.literal(1),
  defaultRevision: z.union([z.literal(2), z.literal(3)]).optional(),
  config: configSchema,
}).strict();

export function serializeConfig(config: RecognitionConfig): string {
  // Validate shape as well as ranges before either storage or export.
  const checked = configSchema.parse(config);
  validateConfig(checked);
  return JSON.stringify({ format: "face-quiz-recognition", version: 1, defaultRevision: 3, config: checked }, null, 2);
}

export function parseConfig(text: string): RecognitionConfig {
  return readConfigFile(text).config;
}

function readConfigFile(text: string) {
  if (new TextEncoder().encode(text).byteLength > MAX_CONFIG_BYTES) {
    throw new Error("Tệp cấu hình vượt quá 64 KB.");
  }
  let data: unknown;
  try { data = JSON.parse(text); }
  catch { throw new Error("Tệp không phải JSON hợp lệ."); }
  const result = fileSchema.safeParse(data);
  if (!result.success) throw new Error("Cấu hình sai định dạng, thiếu trường hoặc phiên bản chưa được hỗ trợ. Hãy dùng tệp xuất từ Playground.");
  validateConfig(result.data.config);
  return result.data;
}

export function restoreStoredConfig(text: string) {
  const file = readConfigFile(text);
  const migrated = file.defaultRevision !== 3;
  if (file.defaultRevision === undefined && file.config.thresholds.browRaise.enter === .45 && file.config.thresholds.browRaise.release === .35) {
    file.config.thresholds.browRaise.enter = .60;
    file.config.thresholds.browRaise.release = .50;
  }
  if (migrated) {
    for (const threshold of Object.values(file.config.thresholds)) threshold.holdMs = 1000;
  }
  return { config: file.config, migrated };
}
