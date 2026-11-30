import { test, expect } from "@playwright/test";
import type { CameraStatus, PoseEngine, PoseUpdatedEvent } from "../contracts";
import { createMotionCameraSession } from "./motion-camera-session";

function deferred<T = void>() {
  let resolve!: (value: T | PromiseLike<T>) => void;
  const promise = new Promise<T>((done) => { resolve = done; });
  return { promise, resolve };
}

class FakeEngine implements PoseEngine {
  provider = "test";
  status: PoseEngine["status"] = "new";
  cameraStatus: CameraStatus = "idle";
  frameListeners = new Set<(event: PoseUpdatedEvent) => void>();
  cameraListeners = new Set<(status: CameraStatus) => void>();
  disposed = 0;
  attached = 0;
  started = 0;
  initializeGate = Promise.resolve();
  async initialize() { await this.initializeGate; this.cameraStatus = "ready"; }
  getMediaStream() { return {} as MediaStream; }
  attachVideo() { this.attached++; }
  start() { this.started++; this.status = "running"; }
  stop() { this.status = "stopped"; }
  dispose() { this.disposed++; this.status = "disposed"; }
  subscribe(listener: (event: PoseUpdatedEvent) => void) {
    this.frameListeners.add(listener);
    return () => { this.frameListeners.delete(listener); };
  }
  subscribeCameraStatus(listener: (status: CameraStatus) => void) {
    this.cameraListeners.add(listener);
    return () => { this.cameraListeners.delete(listener); };
  }
  emitStatus(status: CameraStatus) {
    this.cameraStatus = status;
    for (const listener of Array.from(this.cameraListeners)) listener(status);
  }
}

function video(play: () => Promise<void> = async () => {}) {
  return Object.assign(new EventTarget(), {
    play, pause: () => {}, srcObject: null, readyState: 2, videoWidth: 1280, videoHeight: 720,
  }) as unknown as HTMLVideoElement;
}

test("starts after decoded playback and releases engine, stream and listeners on close", async () => {
  const engine = new FakeEngine();
  const session = createMotionCameraSession(async () => engine);
  const element = video();
  await session.start(element);
  expect(session.getSnapshot().phase).toBe("running");
  expect(engine.started).toBe(1);
  expect(engine.attached).toBe(1);
  session.close();
  expect(engine.disposed).toBe(1);
  expect(engine.frameListeners.size + engine.cameraListeners.size).toBe(0);
  expect(element.srcObject).toBeNull();
  expect(session.getSnapshot()).toMatchObject({ phase: "idle", engine: null, frame: null });
});

test("cancels a pending lazy import and disposes its late engine", async () => {
  const loaded = deferred<PoseEngine>();
  const engine = new FakeEngine();
  const session = createMotionCameraSession(() => loaded.promise);
  const starting = session.start(video());
  session.close();
  loaded.resolve(engine);
  await starting;
  expect(engine.disposed).toBe(1);
  expect(engine.started).toBe(0);
});

test("does not attach video or start inference after cancellation during model initialization", async () => {
  const initialized = deferred();
  const engine = new FakeEngine();
  engine.initializeGate = initialized.promise;
  const session = createMotionCameraSession(async () => engine);
  const starting = session.start(video());
  await Promise.resolve();
  session.close();
  initialized.resolve();
  await starting;
  expect(engine.disposed).toBe(1);
  expect(engine.attached + engine.started).toBe(0);
});

test("cancellation completes even if video.play is still pending", async () => {
  const playback = deferred();
  const engine = new FakeEngine();
  const session = createMotionCameraSession(async () => engine);
  const starting = session.start(video(() => playback.promise));
  await expect.poll(() => session.getSnapshot().engine).toBe(engine);
  session.close();
  await starting;
  expect(engine.started).toBe(0);
  expect(engine.disposed).toBe(1);
});

test("camera failure releases resources and supports retry with a fresh engine", async () => {
  const engines = [new FakeEngine(), new FakeEngine()];
  let next = 0;
  const session = createMotionCameraSession(async () => engines[next++]);
  await session.start(video());
  engines[0].emitStatus("error");
  expect(session.getSnapshot()).toMatchObject({ phase: "error", engine: null, frame: null });
  expect(engines[0].disposed).toBe(1);
  await session.start(video());
  expect(session.getSnapshot().phase).toBe("running");
  session.dispose();
  expect(engines[1].disposed).toBe(1);
});

test("permission denied is actionable and never starts inference", async () => {
  const engine = new FakeEngine();
  engine.initialize = async () => { engine.cameraStatus = "permission-denied"; throw new Error("Permission denied"); };
  const session = createMotionCameraSession(async () => engine);
  await session.start(video());
  expect(session.getSnapshot().cameraStatus).toBe("permission-denied");
  expect(session.getSnapshot().error).toContain("cho phép");
  expect(engine.started).toBe(0);
  expect(engine.disposed).toBe(1);
});
