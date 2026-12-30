import { expect, test } from "@playwright/test";
import { createHandPointer, projectHandPoint, type HandLandmark } from "../../features/fruit-slash/cv/hand-pointer";

function hand(x = 0.5, y = 0.5): HandLandmark[] {
  const landmarks = Array.from({ length: 21 }, () => ({ x: 0.1, y: 0.1 }));
  landmarks[8] = { x, y };
  return landmarks;
}

test("uses index fingertip 8, mirrors X once and maps onto the game coordinates", () => {
  expect(createHandPointer().update(hand(0.25, 0.75), 0)).toEqual({
    cursor: { x: 720, y: 405 }, slash: null,
  });
});

test("a stationary fingertip and small jitter never slice", () => {
  const pointer = createHandPointer();
  for (let time = 0; time <= 500; time += 50) {
    expect(pointer.update(hand(0.5 + (time % 100 ? 0.001 : 0)), time).slash).toBeNull();
  }
});

test("a fast intentional swipe slices after continuous warmup", () => {
  const pointer = createHandPointer();
  for (let time = 0; time <= 200; time += 50) pointer.update(hand(), time);
  const frame = pointer.update(hand(0.45), 250);
  expect(frame.slash?.from).toEqual({ x: 480, y: 270 });
  expect(frame.slash?.to.x).toBeGreaterThan(510);
});

test("does not slice on warmup or smoothing catch-up after the raw hand stops", () => {
  const pointer = createHandPointer();
  pointer.update(hand(), 0);
  expect(pointer.update(hand(0.45), 50).slash).toBeNull();
  for (let time = 100; time <= 200; time += 50) pointer.update(hand(0.45), time);
  expect(pointer.update(hand(0.4), 250).slash).not.toBeNull();
  expect(pointer.update(hand(0.4), 300).slash).toBeNull();
});

test("tracking loss or a long frame gap never connects old and new positions", () => {
  const pointer = createHandPointer();
  for (let time = 0; time <= 200; time += 50) pointer.update(hand(), time);
  expect(pointer.update(undefined, 250)).toEqual({ cursor: null, slash: null });
  expect(pointer.update(hand(0.1), 300).slash).toBeNull();
  expect(pointer.update(hand(0.2), 550).slash).toBeNull();
});

test("hand switches and implausible coordinate jumps reset the slash", () => {
  const pointer = createHandPointer();
  for (let time = 0; time <= 200; time += 50) pointer.update(hand(), time, "Left");
  expect(pointer.update(hand(0.45), 250, "Right").slash).toBeNull();
  expect(pointer.update(hand(0.95), 300, "Right").slash).toBeNull();
});

test("invalid or out-of-view detections clear the cursor", () => {
  const pointer = createHandPointer();
  for (const landmarks of [hand(NaN), hand(-0.1), hand(1.1), hand(0.5, Infinity), hand().slice(0, 8)]) {
    expect(pointer.update(landmarks, 100)).toEqual({ cursor: null, slash: null });
  }
});

test("explicit reset prevents carrying a slash between questions", () => {
  const pointer = createHandPointer();
  for (let time = 0; time <= 200; time += 50) pointer.update(hand(), time);
  pointer.reset();
  expect(pointer.update(hand(0.4), 250).slash).toBeNull();
});

test("4:3 camera cover crops vertically and preserves mirrored fingertip alignment", () => {
  expect(projectHandPoint({ x: 0.25, y: 0.75 }, { width: 640, height: 480 })).toEqual({ x: 720, y: 450 });
  expect(projectHandPoint({ x: 0.5, y: 0 }, { width: 640, height: 480 })).toBeNull();
});

test("wide camera cover crops horizontally instead of stretching the hand", () => {
  expect(projectHandPoint({ x: 0.25, y: 0.5 }, { width: 1920, height: 800 })).toEqual({ x: 804, y: 270 });
  expect(projectHandPoint({ x: 0, y: 0.5 }, { width: 1920, height: 800 })).toBeNull();
});

test("portrait cameras center the image and reject invalid dimensions", () => {
  expect(projectHandPoint({ x: 0.5, y: 0.5 }, { width: 480, height: 640 })).toEqual({ x: 480, y: 270 });
  expect(projectHandPoint({ x: 0.5, y: 0.5 }, { width: 0, height: 640 })).toBeNull();
  expect(projectHandPoint({ x: 0.5, y: 0.5 }, { width: NaN, height: 640 })).toBeNull();
});

test("a cropped-out fingertip breaks the slash before returning to view", () => {
  const pointer = createHandPointer();
  const image = { width: 640, height: 480 };
  for (let time = 0; time <= 200; time += 50) pointer.update(hand(), time, "Left", image);
  expect(pointer.update(hand(0.5, 0), 250, "Left", image)).toEqual({ cursor: null, slash: null });
  expect(pointer.update(hand(0.4), 300, "Left", image).slash).toBeNull();
});

test("slow visible hand movement has a trail without selecting an answer", () => {
  const pointer = createHandPointer();
  for (let time = 0; time <= 200; time += 50) pointer.update(hand(), time);
  const frame = pointer.update(hand(0.49), 250);
  expect(frame.motion?.from).toEqual({ x: 480, y: 270 });
  expect(frame.motion?.to.x).toBeGreaterThan(485);
  expect(frame.slash).toBeNull();
});

test("visual motion also resets on tracking loss and hand switching", () => {
  const pointer = createHandPointer();
  for (let time = 0; time <= 200; time += 50) pointer.update(hand(), time, "Left");
  expect(pointer.update(hand(0.49), 250, "Left").motion).toBeTruthy();
  expect(pointer.update(undefined, 300).motion).toBeFalsy();
  expect(pointer.update(hand(0.48), 350, "Left").motion).toBeFalsy();
  expect(pointer.update(hand(0.47), 400, "Right").motion).toBeFalsy();
});
