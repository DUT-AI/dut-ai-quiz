import type { Point } from "../engine/slash-collision";

export interface HandPointerFrame {
  cursor: Point | null;
  slash: { from: Point; to: Point } | null;
  /** Continuous visible movement, independent of the faster answer-selection gate. */
  motion?: { from: Point; to: Point } | null;
}

export interface HandLandmark { x: number; y: number }
export interface CameraImageSize { width: number; height: number }
export const NO_HAND: HandPointerFrame = { cursor: null, slash: null };
const WIDTH = 960;
const HEIGHT = 540;

/** Match the mirrored, centered object-fit: cover camera background exactly. */
export function projectHandPoint(tip: HandLandmark, image: CameraImageSize): Point | null {
  if (![image.width, image.height, tip.x, tip.y].every(Number.isFinite) || image.width <= 0 || image.height <= 0) return null;
  const scale = Math.max(WIDTH / image.width, HEIGHT / image.height);
  const renderedWidth = image.width * scale;
  const renderedHeight = image.height * scale;
  const point = {
    x: (1 - tip.x) * renderedWidth - (renderedWidth - WIDTH) / 2,
    y: tip.y * renderedHeight - (renderedHeight - HEIGHT) / 2,
  };
  // A fingertip cropped out of the displayed image must not select an unseen fruit.
  return point.x >= 0 && point.x <= WIDTH && point.y >= 0 && point.y <= HEIGHT ? point : null;
}

/** Coordinates are mirrored once, here; inference always sees the original image. */
export function createHandPointer() {
  let previous: { point: Point; raw: Point; time: number; hand: string } | null = null;
  let trackedSince = 0;

  function reset() { previous = null; }

  return {
    reset,
    update(landmarks: readonly HandLandmark[] | undefined, time: number, hand = "unknown", image: CameraImageSize = { width: WIDTH, height: HEIGHT }): HandPointerFrame {
      const tip = landmarks?.[8]; // Index fingertip; middle fingertip is landmark 12.
      if (landmarks?.length !== 21 || !tip || !Number.isFinite(time) ||
        !Number.isFinite(tip.x) || !Number.isFinite(tip.y) ||
        tip.x < 0 || tip.x > 1 || tip.y < 0 || tip.y > 1) {
        reset();
        return NO_HAND;
      }
      const raw = projectHandPoint(tip, image);
      if (!raw) { reset(); return NO_HAND; }
      const dt = previous ? time - previous.time : 0;
      const jump = previous ? Math.hypot(raw.x - previous.raw.x, raw.y - previous.raw.y) : 0;
      if (!previous || dt <= 0 || dt > 180 || jump > 240 || previous.hand !== hand) {
        trackedSince = time;
        previous = { point: raw, raw, time, hand };
        return { cursor: raw, slash: null };
      }

      // Time-based smoothing reduces jitter without adding a long trailing lag.
      const alpha = 1 - Math.exp(-dt / 35);
      const point = {
        x: previous.point.x + (raw.x - previous.point.x) * alpha,
        y: previous.point.y + (raw.y - previous.point.y) * alpha,
      };
      const from = previous.point;
      const speed = Math.hypot(point.x - from.x, point.y - from.y) * 1000 / dt;
      const rawSpeed = jump * 1000 / dt;
      previous = { point, raw, time, hand };
      // Never connect a returning hand or an implausible tracking jump to an old slash.
      const slicing = time - trackedSince >= 200 && speed >= 420 && rawSpeed >= 420 && rawSpeed <= 4500;
      const motion = rawSpeed >= 30 && Math.hypot(point.x - from.x, point.y - from.y) >= 1.2
        ? { from, to: point } : null;
      return { cursor: point, slash: slicing ? { from, to: point } : null, motion };
    },
  };
}
