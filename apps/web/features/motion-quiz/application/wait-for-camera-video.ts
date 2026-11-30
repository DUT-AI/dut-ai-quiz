/** Wait for both playback and a decoded frame; abort also cancels pending play(). */
export function waitForCameraVideo(video: HTMLVideoElement, signal: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal.aborted) { reject(new Error("Camera startup cancelled.")); return; }
    let playing = false;
    const cleanup = () => {
      clearTimeout(timer);
      video.removeEventListener("loadeddata", ready);
      video.removeEventListener("error", failed);
      signal.removeEventListener("abort", cancelled);
    };
    const finish = (error?: Error) => { cleanup(); error ? reject(error) : resolve(); };
    const ready = () => { if (playing && video.readyState >= 2) finish(); };
    const failed = () => finish(new Error("Không thể đọc hình ảnh từ camera."));
    const cancelled = () => finish(new Error("Camera startup cancelled."));
    const timer = setTimeout(() => finish(new Error("Camera chưa sẵn sàng. Vui lòng thử lại.")), 10_000);
    video.addEventListener("loadeddata", ready);
    video.addEventListener("error", failed);
    signal.addEventListener("abort", cancelled, { once: true });
    try {
      void video.play().then(() => { playing = true; ready(); }).catch(failed);
    } catch { failed(); }
  });
}
