import type { HandLandmark } from "./hand-pointer";

export const HAND_MODEL_PATH = "/mediapipe/models/hand_landmarker.task";
export const HAND_MODEL_BYTES = 7_819_105;
export const HAND_MODEL_SHA256 = "fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1";

export interface HandDetector {
  detectForVideo(video: HTMLVideoElement, timestamp: number): {
    landmarks: readonly (readonly HandLandmark[])[];
    handedness: readonly (readonly { categoryName: string }[])[];
  };
  close(): void;
}

export async function loadHandDetector(): Promise<HandDetector> {
  // Lazy-loaded only after an explicit click on Bật camera.
  const { FilesetResolver, HandLandmarker } = await import("@mediapipe/tasks-vision");
  const files = await FilesetResolver.forVisionTasks("/mediapipe/wasm");
  return HandLandmarker.createFromOptions(files, {
    baseOptions: { modelAssetPath: HAND_MODEL_PATH, delegate: "CPU" },
    runningMode: "VIDEO",
    numHands: 1,
    minHandDetectionConfidence: 0.6,
    minHandPresenceConfidence: 0.6,
    minTrackingConfidence: 0.6,
  });
}
