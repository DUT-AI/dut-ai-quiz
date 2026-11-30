import { z } from "zod";
import { ACTION_IDS } from "./index";

// Runtime validation is confined to the external computer-vision boundary.
const confidence = z.number().finite().min(0).max(1);
export const poseFrameSchema = z.object({
  timestampMs: z.number().finite().nonnegative(),
  detectedAction: z.enum(ACTION_IDS).nullable(),
  confidence,
  trackingStatus: z.enum(["tracking", "lost", "unavailable"]),
  landmarks: z.array(z.object({
    x: z.number().finite(), y: z.number().finite(), z: z.number().finite(),
    visibility: confidence.optional(), presence: confidence.optional(),
  })),
}).superRefine((frame, context) => {
  if (frame.trackingStatus === "tracking" && frame.landmarks.length !== 33) {
    context.addIssue({ code: "custom", path: ["landmarks"], message: "Tracking requires exactly 33 indexed landmarks." });
  }
  if (frame.trackingStatus !== "tracking" &&
    (frame.landmarks.length !== 0 || frame.detectedAction !== null || frame.confidence !== 0)) {
    context.addIssue({ code: "custom", message: "Lost/unavailable tracking must contain no pose or action." });
  }
});
