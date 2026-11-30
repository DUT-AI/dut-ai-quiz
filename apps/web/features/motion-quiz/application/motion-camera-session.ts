import type { CameraStatus, PoseEngine, PoseFrameResult } from "../contracts";
import { waitForCameraVideo } from "./wait-for-camera-video";

export interface MotionCameraSnapshot {
  phase: "idle" | "starting" | "running" | "error";
  cameraStatus: CameraStatus;
  engine: PoseEngine | null;
  frame: PoseFrameResult | null;
  error: string | null;
  sourceWidth: number;
  sourceHeight: number;
}

export const EMPTY_CAMERA: MotionCameraSnapshot = {
  phase: "idle", cameraStatus: "idle", engine: null, frame: null, error: null,
  sourceWidth: 1280, sourceHeight: 720,
};

/** Application orchestration depends only on the PoseEngine port. */
export function createMotionCameraSession(createEngine: () => Promise<PoseEngine>) {
  let snapshot = EMPTY_CAMERA;
  let disposed = false;
  let engine: PoseEngine | null = null;
  let video: HTMLVideoElement | null = null;
  let operation: AbortController | null = null;
  const listeners = new Set<() => void>();
  let unsubscribeFrames: (() => void) | null = null;
  let unsubscribeCamera: (() => void) | null = null;

  function publish(change: Partial<MotionCameraSnapshot>) {
    if (disposed) return;
    snapshot = { ...snapshot, ...change };
    for (const listener of Array.from(listeners)) listener();
  }

  function release() {
    operation?.abort();
    operation = null;
    unsubscribeFrames?.();
    unsubscribeCamera?.();
    unsubscribeFrames = unsubscribeCamera = null;
    const previous = engine;
    engine = null;
    previous?.dispose();
    if (video) { video.pause(); video.srcObject = null; video = null; }
  }

  function fail(cause: unknown, status: CameraStatus) {
    release();
    publish({ phase: "error", cameraStatus: status, engine: null, frame: null, error: cameraErrorMessage(cause, status) });
  }

  return {
    getSnapshot: () => snapshot,
    subscribe(listener: () => void) {
      listeners.add(listener);
      return () => { listeners.delete(listener); };
    },
    async start(element: HTMLVideoElement) {
      if (disposed || snapshot.phase === "starting" || snapshot.phase === "running") return;
      release();
      const controller = new AbortController();
      operation = controller;
      video = element;
      publish({ phase: "starting", cameraStatus: "initializing", engine: null, frame: null, error: null });
      let current: PoseEngine | null = null;
      try {
        current = await createEngine();
        if (disposed || controller.signal.aborted) { current.dispose(); return; }
        engine = current;
        const activeEngine = current;
        publish({ engine: current });
        unsubscribeFrames = current.subscribe((event) => {
          if (!disposed && engine === activeEngine && snapshot.phase === "running") publish({ frame: event.payload.frame });
        });
        unsubscribeCamera = current.subscribeCameraStatus((status) => {
          if (disposed || engine !== activeEngine) return;
          publish({ cameraStatus: status });
          if (snapshot.phase === "running" && status !== "ready") fail(null, status);
        });
        await current.initialize();
        if (disposed || controller.signal.aborted || engine !== current) return;
        const stream = current.getMediaStream();
        if (!stream) throw new Error("Không có hình ảnh từ camera.");
        element.srcObject = stream;
        await waitForCameraVideo(element, controller.signal);
        if (disposed || controller.signal.aborted || engine !== current) return;
        current.attachVideo(element);
        publish({ phase: "running", cameraStatus: current.cameraStatus, sourceWidth: element.videoWidth || 1280, sourceHeight: element.videoHeight || 720 });
        current.start();
      } catch (cause) {
        if (disposed || controller.signal.aborted || (current && engine !== current)) return;
        const status = current?.cameraStatus ?? "error";
        fail(cause, status === "ready" || status === "idle" ? "error" : status);
      }
    },
    close() {
      if (disposed) return;
      release();
      if (snapshot !== EMPTY_CAMERA && (snapshot.phase !== "idle" || snapshot.engine !== null)) {
        publish({ phase: "idle", cameraStatus: "stopped", engine: null, frame: null, error: null });
      }
    },
    dispose() {
      if (disposed) return;
      disposed = true;
      release();
      listeners.clear();
    },
  };
}

function cameraErrorMessage(cause: unknown, status: CameraStatus): string {
  if (status === "permission-denied") return "Bạn chưa cho phép dùng camera. Cho phép truy cập trong trình duyệt rồi thử lại.";
  if (status === "not-found") return "Không tìm thấy camera. Kết nối camera rồi thử lại.";
  if (status === "stopped") return "Camera đã ngắt kết nối. Kiểm tra thiết bị rồi bật lại.";
  if (cause instanceof Error && cause.name === "NotReadableError") return "Camera đang bận hoặc không truy cập được. Đóng ứng dụng khác đang dùng camera rồi thử lại.";
  return cause instanceof Error ? cause.message : "Nhận diện chuyển động bị gián đoạn. Vui lòng bật lại camera.";
}

export type MotionCameraSession = ReturnType<typeof createMotionCameraSession>;
