import { waitForCameraVideo } from "@/features/motion-quiz/application/wait-for-camera-video";
import { loadHandDetector, type HandDetector } from "./hand-model";
import { createHandPointer, NO_HAND, type HandPointerFrame } from "./hand-pointer";

export interface HandCameraStatus {
  phase: "idle" | "loading" | "running" | "error";
  message: string;
}

export interface HandCameraDependencies {
  loadDetector(): Promise<HandDetector>;
  getStream(): Promise<MediaStream>;
  waitForVideo(video: HTMLVideoElement, signal: AbortSignal): Promise<void>;
  schedule(callback: FrameRequestCallback): number;
  cancel(id: number): void;
  now(): number;
}

const BROWSER: HandCameraDependencies = {
  loadDetector: loadHandDetector,
  getStream: () => {
    if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) {
      throw new Error("Camera cần HTTPS hoặc localhost và trình duyệt hỗ trợ truy cập camera.");
    }
    return navigator.mediaDevices.getUserMedia({
      audio: false,
      video: { facingMode: "user", width: { ideal: 640 }, height: { ideal: 360 }, frameRate: { ideal: 30, max: 30 } },
    });
  },
  waitForVideo: waitForCameraVideo,
  schedule: (callback) => requestAnimationFrame(callback),
  cancel: (id) => cancelAnimationFrame(id),
  now: () => performance.now(),
};

/** One activation owns its model, stream and frame loop, including late async results. */
export function createHandCameraSession(
  video: HTMLVideoElement,
  onFrame: (frame: HandPointerFrame) => void,
  onStatus: (status: HandCameraStatus) => void,
  dependencies: HandCameraDependencies = BROWSER,
) {
  const pointer = createHandPointer();
  const abort = new AbortController();
  let disposed = false;
  let started = false;
  let detector: HandDetector | null = null;
  let stream: MediaStream | null = null;
  let scheduled: number | null = null;
  let lastInference = -Infinity;
  let lastVideoTime = -1;
  let lastDecodedAt = 0;
  let stale = false;
  const trackListeners: { track: MediaStreamTrack; listener: () => void }[] = [];

  function resetPointer() { pointer.reset(); onFrame(NO_HAND); }

  function release() {
    disposed = true;
    abort.abort();
    if (scheduled !== null) dependencies.cancel(scheduled);
    scheduled = null;
    trackListeners.forEach(({ track, listener }) => track.removeEventListener("ended", listener));
    trackListeners.length = 0;
    stream?.getTracks().forEach((track) => track.stop());
    stream = null;
    video.pause();
    video.srcObject = null;
    // Cleanup must still finish if the SDK throws during resource destruction.
    try { detector?.close(); } catch { /* Camera tracks have already been released. */ }
    detector = null;
    resetPointer();
  }

  function fail(error: unknown) {
    if (disposed) return;
    release();
    onStatus({ phase: "error", message: cameraErrorMessage(error) });
  }

  function tick(timestamp: number) {
    scheduled = null;
    if (disposed || !detector) return;
    try {
      if (video.readyState >= 2 && video.currentTime !== lastVideoTime && timestamp - lastInference >= 50) {
        lastVideoTime = video.currentTime;
        lastDecodedAt = timestamp;
        lastInference = timestamp;
        stale = false;
        const result = detector.detectForVideo(video, timestamp);
        onFrame(pointer.update(result.landmarks[0], timestamp, result.handedness[0]?.[0]?.categoryName, {
          width: video.videoWidth, height: video.videoHeight,
        }));
      } else if (timestamp - lastDecodedAt > 300 && !stale) {
        stale = true;
        resetPointer();
      }
      if (timestamp - lastDecodedAt > 5000) {
        throw new Error("Camera không còn gửi hình ảnh. Hãy bật lại camera.");
      }
      scheduled = dependencies.schedule(tick);
    } catch (error) { fail(error); }
  }

  return {
    resetPointer,
    async start() {
      if (started || disposed) return;
      started = true;
      onStatus({ phase: "loading", message: "Đang tải nhận diện bàn tay…" });
      try {
        const loaded = await dependencies.loadDetector();
        if (disposed) { loaded.close(); return; }
        detector = loaded;
        onStatus({ phase: "loading", message: "Đang chờ quyền camera…" });
        const acquired = await dependencies.getStream();
        if (disposed) { acquired.getTracks().forEach((track) => track.stop()); return; }
        stream = acquired;
        for (const track of acquired.getTracks()) {
          const listener = () => fail(new Error("Camera đã bị ngắt kết nối. Hãy bật lại camera."));
          track.addEventListener("ended", listener);
          trackListeners.push({ track, listener });
        }
        video.srcObject = acquired;
        onStatus({ phase: "loading", message: "Đang khởi động camera…" });
        await dependencies.waitForVideo(video, abort.signal);
        if (disposed) return;
        lastDecodedAt = dependencies.now();
        onStatus({ phase: "running", message: "Đưa một bàn tay vào camera, dùng ngón trỏ để chém." });
        scheduled = dependencies.schedule(tick);
      } catch (error) { fail(error); }
    },
    stop() {
      if (disposed) return;
      release();
      onStatus({ phase: "idle", message: "Camera đang tắt." });
    },
  };
}

export type HandCameraSession = ReturnType<typeof createHandCameraSession>;

function cameraErrorMessage(error: unknown) {
  // Browser permission errors can originate in another realm (e.g. an iframe).
  const name = typeof error === "object" && error !== null && "name" in error ? String(error.name) : "";
  if (name === "NotAllowedError" || name === "SecurityError") return "Chưa được phép dùng camera. Hãy cho phép camera trong trình duyệt rồi thử lại.";
  if (name === "NotFoundError" || name === "DevicesNotFoundError") return "Không tìm thấy camera trên thiết bị này. Bạn vẫn có thể chơi bằng chuột.";
  if (name === "NotReadableError" || name === "TrackStartError") return "Không mở được camera. Hãy đóng ứng dụng khác đang dùng camera rồi thử lại.";
  return error instanceof Error ? error.message : "Không khởi động được nhận diện bàn tay. Hãy thử lại camera.";
}
