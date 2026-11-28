import { test, expect } from "@playwright/test";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import type { ActionId } from "../contracts";
import { poseFrameSchema } from "../contracts/pose-frame-schema";
import { classifyPose, selectAction } from "./domain/classifiers/action-selector";
import { PoseFrameProcessor } from "./domain/pose-frame-processor";
import { CameraManager } from "./infrastructure/camera/camera-manager";
import { LOCAL_MEDIAPIPE_ASSETS } from "./infrastructure/mediapipe/mediapipe-assets";
import { createMotionController } from "../engine/motion-controller";
import {
  createYPose, createLeanPose, createHeartPose, createCrossArmsPose,
  createSalutePose, createDabPose, createThinkingPose,
} from "./domain/classifiers/pose-fixtures.test-helper";

const examples = [
  ["ACT_01", createYPose], ["ACT_02", () => createLeanPose("left")],
  ["ACT_03", () => createLeanPose("right")], ["ACT_04", createHeartPose],
  ["ACT_05", createCrossArmsPose], ["ACT_06", createSalutePose],
  ["ACT_07", () => createDabPose("left")], ["ACT_08", () => createThinkingPose("right")],
] as const;

for (const [action, createPose] of examples) {
  test(`classifies ${action} using the original pose fixtures`, () => {
    expect(classifyPose(createPose())).toMatchObject({ detectedAction: action });
    expect(classifyPose(createPose()).confidence).toBeGreaterThanOrEqual(0.7);
  });
}

test("rejects ambiguous or low-confidence actions", () => {
  const scores = (first: number, second: number) => [
    { actionId: "ACT_01" as ActionId, score: first },
    { actionId: "ACT_04" as ActionId, score: second },
  ];
  expect(selectAction(scores(0.69, 0.2)).detectedAction).toBeNull();
  expect(selectAction(scores(0.85, 0.8)).detectedAction).toBeNull();
});

test("classified frames confirm the displayed mapped option once after a continuous hold", () => {
  const controller = createMotionController({ rng: () => 0.5, minConfidence: 0.7, maxFrameGapMs: 250 });
  const generation = controller.selectQuestion("pose-pipeline", ["option-1", "option-2", "option-3", "option-4"], 0);
  controller.setActive(true, 0);
  const action = controller.getState().mapping!.optionMap["option-1"];
  const createPose = examples.find(([candidate]) => candidate === action)![1];
  let now = 0;
  const processor = new PoseFrameProcessor({ now: () => now });
  const confirmations = [];
  for (now = 0; now <= 2000; now += 100) {
    const confirmation = controller.processFrame(poseFrameSchema.parse(processor.processTracking(createPose())), generation);
    if (confirmation) confirmations.push(confirmation);
  }
  expect(confirmations).toEqual([{ questionId: "pose-pipeline", optionId: "option-1", generation }]);
  expect(controller.getState().holdProgress).toBe(1);
});

test("tracking loss resets smoothing and keeps frame timestamps monotonic", () => {
  let time = 100;
  const processor = new PoseFrameProcessor({ now: () => time });
  expect(poseFrameSchema.parse(processor.processTracking(createYPose())).detectedAction).toBe("ACT_01");
  time = 50;
  expect(processor.processLost()).toEqual({ timestampMs: 100, detectedAction: null, confidence: 0, landmarks: [], trackingStatus: "lost" });
  time = 150;
  expect(processor.processTracking(createHeartPose()).detectedAction).toBe("ACT_04");
});

test("validates the external pose boundary before consumers receive a frame", () => {
  const processor = new PoseFrameProcessor({ now: () => 1 });
  const frame = processor.processTracking(createYPose());
  expect(poseFrameSchema.safeParse({ ...frame, landmarks: frame.landmarks.slice(1) }).success).toBe(false);
  expect(poseFrameSchema.safeParse({ ...frame, trackingStatus: "lost" }).success).toBe(false);
  expect(poseFrameSchema.safeParse({ ...frame, confidence: Number.NaN }).success).toBe(false);
});

test("late camera permission is released when initialization was cancelled", async () => {
  let stopped = 0;
  let resolvePermission!: (stream: MediaStream) => void;
  const permission = new Promise<MediaStream>((resolve) => { resolvePermission = resolve; });
  const manager = new CameraManager({ getUserMedia: () => permission });
  const initializing = manager.initialize();
  const rejected = expect(initializing).rejects.toThrow("disposed");
  await Promise.resolve();
  manager.dispose();
  resolvePermission({ getTracks: () => [{ stop: () => { stopped++; } }] } as unknown as MediaStream);
  await rejected;
  expect(stopped).toBe(1);
});

for (const asset of LOCAL_MEDIAPIPE_ASSETS) {
  test(`serves the original verified model/SDK asset: ${asset.path}`, () => {
    const data = readFileSync(resolve(__dirname, "../../..", asset.path));
    expect(data.byteLength).toBe(asset.bytes);
    expect(createHash("sha256").update(new Uint8Array(data)).digest("hex")).toBe(asset.sha256);
  });
}
