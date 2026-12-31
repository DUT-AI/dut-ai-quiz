import { EXPRESSIONS, validateConfig, type Expression, type ExpressionScores, type RecognitionConfig } from "../config/recognition";
import type { FaceFrame } from "../contracts/face-frame";
import { emptyScores, REQUIRED_CHANNELS, scoreExpressions, validFeatures } from "../domain/face-scoring";

export interface RecognitionResult {
  phase: "waiting" | "ready" | "holding" | "confirmed";
  candidate: Expression | null;
  scores: ExpressionScores;
  progress: number;
  reason: string;
  justConfirmed: boolean;
}
export function createFaceController(config: RecognitionConfig) {
  validateConfig(config);
  let ema: Record<string, number> | null = null;
  let lastTimestamp: number | null = null;
  let neutralSince: number | null = null;
  let holdSince: number | null = null;
  let result: RecognitionResult;
  function reset(reason = "Thả lỏng khuôn mặt để bắt đầu."): RecognitionResult {
    ema = null;
    lastTimestamp = neutralSince = holdSince = null;
    result = { phase: "waiting", candidate: null, scores: emptyScores(), progress: 0, reason, justConfirmed: false };
    return result;
  }
  reset();
  function update(frame: FaceFrame, now = frame.capturedAt): RecognitionResult {
    if (!Number.isFinite(frame.capturedAt) || frame.capturedAt < 0 || !Number.isFinite(now) ||
      now < frame.capturedAt || now - frame.capturedAt > config.maxGapMs) return reset("Frame đã hết hạn.");
    if (lastTimestamp !== null && frame.capturedAt <= lastTimestamp) return { ...result, justConfirmed: false };
    if (frame.faces !== 1 || !validFeatures(frame.scores)) {
      return reset(frame.faces > 1 ? "Chỉ để một người trong khung hình." : frame.faces === 0 ? "Chưa thấy khuôn mặt." : "Thiếu dữ liệu khuôn mặt hợp lệ.");
    }
    const timestamp = frame.capturedAt;
    if (lastTimestamp !== null && timestamp - lastTimestamp > config.maxGapMs) reset("Tín hiệu bị gián đoạn. Hãy thả lỏng.");
    const alpha = lastTimestamp === null ? 1 : 1 - Math.pow(1 - config.alpha, (timestamp - lastTimestamp) / (1000 / 30));
    const previous = ema;
    ema = Object.fromEntries(REQUIRED_CHANNELS.map(name => [
      name, previous ? previous[name] + alpha * (frame.scores[name] - previous[name]) : frame.scores[name],
    ]));
    lastTimestamp = timestamp;
    const scores = scoreExpressions(ema, config);
    const raw = scoreExpressions(frame.scores, config);
    result = { ...result, scores, justConfirmed: false };
    const neutral = EXPRESSIONS.every(name => scores[name] < config.thresholds[name].release && raw[name] < config.thresholds[name].release);
    if (result.phase === "waiting" || result.phase === "confirmed") {
      if (!neutral) neutralSince = null;
      else if (neutralSince === null) neutralSince = timestamp;
      if (neutralSince !== null && timestamp - neutralSince >= config.neutralMs) {
        result = { ...result, phase: "ready", candidate: null, progress: 0, reason: "Sẵn sàng nhận biểu cảm." };
        neutralSince = null;
      }
      return result;
    }
    const strength = (name: Expression, release = false) => {
      const threshold = release ? config.thresholds[name].release : config.thresholds[name].enter;
      return (scores[name] - threshold) / (1 - threshold);
    };
    const ranked = [...EXPRESSIONS].sort((a, b) => strength(b) - strength(a));
    const winner = ranked[0];
    const clearWinner = strength(winner) >= 0 && strength(winner) - strength(ranked[1]) >= config.margin;
    const current = result.candidate;
    if (result.phase === "holding" && current) {
      const competitors = EXPRESSIONS.filter(name => name !== current);
      const rival = Math.max(...competitors.map(name => strength(name)));
      const canHold = scores[current] >= config.thresholds[current].release &&
        raw[current] >= config.thresholds[current].release &&
        strength(current, true) - rival >= config.margin &&
        (rival < 0 || (clearWinner && winner === current));
      if (canHold && holdSince !== null) {
        const progress = Math.min(1, (timestamp - holdSince) / config.thresholds[current].holdMs);
        result = { ...result, progress, phase: progress === 1 ? "confirmed" : "holding",
          justConfirmed: progress === 1, reason: progress === 1 ? "Đã xác nhận. Thả lỏng để thử tiếp." : "Tiếp tục giữ biểu cảm." };
        return result;
      }
      holdSince = null;
      result = { ...result, phase: "ready", candidate: null, progress: 0, reason: "Đã hủy giữ do thả hoặc đổi biểu cảm." };
      return result;
    }
    if (clearWinner && raw[winner] >= config.thresholds[winner].enter) {
      holdSince = timestamp;
      result = { ...result, phase: "holding", candidate: winner, progress: 0, reason: "Giữ biểu cảm để xác nhận." };
    } else result = { ...result, reason: neutral ? "Sẵn sàng nhận biểu cảm." : "Điểm thấp hoặc biểu cảm xung đột." };
    return result;
  }
  return { update, reset };
}
