export const EXPRESSIONS = ["smile", "mouthOpen", "wink", "browRaise"] as const;
export type Expression = typeof EXPRESSIONS[number];
export type ExpressionScores = Record<Expression, number>;
export const EXPRESSION_LABELS: Record<Expression, string> = {
  smile: "Cười rộng", mouthOpen: "Há miệng",
  wink: "Nháy một mắt", browRaise: "Nhướng mày",
};
export const EXPRESSION_EMOJIS: Record<Expression, string> = {
  smile: "😄", mouthOpen: "😮", wink: "😉", browRaise: "🤨",
};
export interface RecognitionConfig {
  thresholds: Record<Expression, { enter: number; release: number; holdMs: number }>;
  weights: {
    smile: number; cheek: number; puckerPenalty: number;
    jaw: number; funnel: number; smilePenalty: number; innerBrow: number;
  };
  alpha: number;
  margin: number;
  neutralMs: number;
  maxGapMs: number;
}
export function defaultConfig(): RecognitionConfig {
  return {
    thresholds: {
      smile: { enter: .60, release: .50, holdMs: 1000 },
      mouthOpen: { enter: .45, release: .30, holdMs: 1000 },
      wink: { enter: .25, release: .20, holdMs: 1000 },
      browRaise: { enter: .60, release: .50, holdMs: 1000 },
    },
    weights: { smile: .85, cheek: .15, puckerPenalty: .20, jaw: .90, funnel: .10, smilePenalty: .55, innerBrow: .50 },
    alpha: .40, margin: .15, neutralMs: 300, maxGapMs: 150,
  };
}
export function validateConfig(config: RecognitionConfig) {
  for (const value of Object.values(config.weights)) {
    if (!Number.isFinite(value) || value < 0 || value > 1) throw new Error("Trọng số phải nằm trong [0, 1].");
  }
  for (const value of Object.values(config.thresholds)) {
    if (!Number.isFinite(value.enter) || !Number.isFinite(value.release) ||
      value.release < 0 || value.enter >= 1 || value.release >= value.enter ||
      !Number.isFinite(value.holdMs) || value.holdMs < 100 || value.holdMs > 5000) {
      throw new Error("Ngưỡng ra phải thấp hơn ngưỡng vào, thời gian giữ từ 100 đến 5000 ms.");
    }
  }
  if (!Number.isFinite(config.alpha) || config.alpha <= 0 || config.alpha > 1 ||
      !Number.isFinite(config.margin) || config.margin < 0 || config.margin > 1 ||
      !Number.isFinite(config.neutralMs) || config.neutralMs < 100 || config.neutralMs > 5000 ||
      !Number.isFinite(config.maxGapMs) || config.maxGapMs < 50 || config.maxGapMs > 1000) {
    throw new Error("Tham số xử lý tín hiệu không hợp lệ.");
  }
}
