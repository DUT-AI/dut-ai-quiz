import { describe, expect, it, vi } from "vitest";
import { createHandCameraSession, type HandCameraDependencies } from "../../../features/fruit-slash/cv/hand-camera-session";
import type { HandDetector } from "../../../features/fruit-slash/cv/hand-model";

function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((done) => { resolve = done; });
  return { promise, resolve };
}

function setup(overrides: Partial<HandCameraDependencies> = {}) {
  const video = document.createElement("video");
  vi.spyOn(video, "pause").mockImplementation(() => {});
  Object.defineProperty(video, "readyState", { value: 2 });
  const track = Object.assign(new EventTarget(), { stop: vi.fn() });
  const stream = { getTracks: () => [track] } as unknown as MediaStream;
  const detector: HandDetector = { detectForVideo: vi.fn(() => ({ landmarks: [], handedness: [] })), close: vi.fn() };
  const callbacks = new Map<number, FrameRequestCallback>();
  let nextId = 0;
  const dependencies: HandCameraDependencies = {
    loadDetector: vi.fn(async () => detector),
    getStream: vi.fn(async () => stream),
    waitForVideo: vi.fn(async () => {}),
    schedule: (callback) => { callbacks.set(++nextId, callback); return nextId; },
    cancel: (id) => { callbacks.delete(id); },
    now: () => 0,
    ...overrides,
  };
  const onFrame = vi.fn();
  const onStatus = vi.fn();
  const session = createHandCameraSession(video, onFrame, onStatus, dependencies);
  function tick(timestamp: number, videoTime: number) {
    video.currentTime = videoTime;
    const entry = callbacks.entries().next().value;
    if (!entry) throw new Error("Expected a scheduled camera frame");
    callbacks.delete(entry[0]);
    entry[1](timestamp);
  }
  return { video, track, stream, detector, dependencies, callbacks, onFrame, onStatus, session, tick };
}

describe("fruit slash hand camera lifecycle", () => {
  it("only starts explicitly, performs inference and releases resources on stop", async () => {
    const f = setup();
    expect(f.dependencies.loadDetector).not.toHaveBeenCalled();
    await f.session.start();
    expect(f.onStatus).toHaveBeenLastCalledWith(expect.objectContaining({ phase: "running" }));
    expect(f.video.srcObject).toBe(f.stream);
    f.tick(100, 0.1);
    expect(f.detector.detectForVideo).toHaveBeenCalledTimes(1);
    f.session.stop();
    expect(f.track.stop).toHaveBeenCalledOnce();
    expect(f.detector.close).toHaveBeenCalledOnce();
    expect(f.video.srcObject).toBeNull();
    expect(f.callbacks.size).toBe(0);
    expect(f.onFrame).toHaveBeenLastCalledWith({ cursor: null, slash: null });
    f.session.stop();
    expect(f.track.stop).toHaveBeenCalledOnce();
  });

  it("closing while model loads never asks for a camera and closes the late model", async () => {
    const loading = deferred<HandDetector>();
    const f = setup({ loadDetector: () => loading.promise });
    const starting = f.session.start();
    f.session.stop();
    loading.resolve(f.detector);
    await starting;
    expect(f.dependencies.getStream).not.toHaveBeenCalled();
    expect(f.detector.close).toHaveBeenCalledOnce();
    expect(f.callbacks.size).toBe(0);
  });

  it("closing during a pending permission prompt stops a stream that arrives late", async () => {
    const acquiring = deferred<MediaStream>();
    const getStream = vi.fn(() => acquiring.promise);
    const f = setup({ getStream });
    const starting = f.session.start();
    await vi.waitFor(() => expect(getStream).toHaveBeenCalledOnce());
    f.session.stop();
    acquiring.resolve(f.stream);
    await starting;
    expect(f.track.stop).toHaveBeenCalledOnce();
    expect(f.video.srcObject).toBeNull();
    expect(f.detector.close).toHaveBeenCalledOnce();
  });

  it("cancels pending video startup and releases acquired tracks immediately", async () => {
    let signal: AbortSignal | undefined;
    const waitForVideo = vi.fn((_video: HTMLVideoElement, abortSignal: AbortSignal) => {
      signal = abortSignal;
      return new Promise<void>((_resolve, reject) => {
        abortSignal.addEventListener("abort", () => reject(new Error("Cancelled")), { once: true });
      });
    });
    const f = setup({ waitForVideo });
    const starting = f.session.start();
    await vi.waitFor(() => expect(waitForVideo).toHaveBeenCalledOnce());
    f.session.stop();
    await starting;
    expect(signal?.aborted).toBe(true);
    expect(f.track.stop).toHaveBeenCalledOnce();
    expect(f.detector.close).toHaveBeenCalledOnce();
    expect(f.onStatus).toHaveBeenLastCalledWith(expect.objectContaining({ phase: "idle" }));
  });

  it("permission denial releases the model and reports a retryable error", async () => {
    const f = setup({ getStream: async () => { throw new DOMException("Denied", "NotAllowedError"); } });
    await f.session.start();
    expect(f.onStatus).toHaveBeenLastCalledWith({ phase: "error", message: expect.stringContaining("cho phép") });
    expect(f.detector.close).toHaveBeenCalledOnce();
    expect(f.callbacks.size).toBe(0);
  });

  it("camera disconnect and inference failure stop all tracks and the loop", async () => {
    const f = setup();
    await f.session.start();
    f.track.dispatchEvent(new Event("ended"));
    expect(f.track.stop).toHaveBeenCalledOnce();
    expect(f.callbacks.size).toBe(0);
    expect(f.onStatus).toHaveBeenLastCalledWith(expect.objectContaining({ phase: "error" }));

    const other = setup();
    vi.mocked(other.detector.detectForVideo).mockImplementation(() => { throw new Error("Inference failed"); });
    await other.session.start();
    other.tick(100, 0.1);
    expect(other.track.stop).toHaveBeenCalledOnce();
    expect(other.detector.close).toHaveBeenCalledOnce();
    expect(other.callbacks.size).toBe(0);
  });

  it("processes only fresh frames at most 20 times per second", async () => {
    const f = setup();
    await f.session.start();
    f.tick(100, 0.1);
    f.tick(120, 0.12);
    f.tick(150, 0.15);
    f.tick(220, 0.15);
    expect(f.detector.detectForVideo).toHaveBeenCalledTimes(2);
    f.tick(500, 0.15);
    expect(f.onFrame).toHaveBeenLastCalledWith({ cursor: null, slash: null });
    f.tick(5200, 0.15);
    expect(f.track.stop).toHaveBeenCalledOnce();
    expect(f.onStatus).toHaveBeenLastCalledWith(expect.objectContaining({ phase: "error" }));
  });
});
