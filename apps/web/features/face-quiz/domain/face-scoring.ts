import type { ExpressionScores, RecognitionConfig } from "../config/recognition";

export const REQUIRED_CHANNELS = [
  "mouthSmileLeft", "mouthSmileRight", "cheekSquintLeft", "cheekSquintRight",
  "mouthPucker", "jawOpen", "mouthFunnel", "eyeBlinkLeft", "eyeBlinkRight",
  "browInnerUp", "browOuterUpLeft", "browOuterUpRight",
] as const;
export const emptyScores = (): ExpressionScores => ({ smile: 0, mouthOpen: 0, wink: 0, browRaise: 0 });
const clamp = (value: number) => Math.max(0, Math.min(1, value));
export function validFeatures(features: Record<string, number>) {
  return REQUIRED_CHANNELS.every(name => Number.isFinite(features[name]) && features[name] >= 0 && features[name] <= 1);
}
export function scoreExpressions(f: Record<string, number>, config: RecognitionConfig): ExpressionScores {
  const w = config.weights;
  const smile = (f.mouthSmileLeft + f.mouthSmileRight) / 2;
  const cheek = (f.cheekSquintLeft + f.cheekSquintRight) / 2;
  return {
    smile: clamp(w.smile * smile + w.cheek * cheek - w.puckerPenalty * f.mouthPucker),
    mouthOpen: clamp(w.jaw * f.jawOpen + w.funnel * f.mouthFunnel - w.smilePenalty * smile),
    wink: Math.abs(f.eyeBlinkLeft - f.eyeBlinkRight),
    browRaise: clamp(w.innerBrow * f.browInnerUp + (1 - w.innerBrow) * Math.min(f.browOuterUpLeft, f.browOuterUpRight)),
  };
}
