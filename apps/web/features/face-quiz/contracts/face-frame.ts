export interface FaceFrame {
  faces: number;
  scores: Record<string, number>;
  capturedAt: number;
  inferenceMs: number;
}

export type FaceRequest =
  | { type: "init"; origin: string }
  | { type: "frame"; bitmap: ImageBitmap; capturedAt: number };

export type FaceResponse =
  | { type: "ready" }
  | { type: "result"; frame: FaceFrame }
  | { type: "error"; message: string };
