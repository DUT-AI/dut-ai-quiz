"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import type { FaceFrame, FaceRequest, FaceResponse } from "../contracts/face-frame";

export function useFaceCamera(onFrame?: (frame: FaceFrame) => void, onReset?: () => void) {
  const callbacks = useRef({ onFrame, onReset });
  callbacks.current = { onFrame, onReset };
  const videoRef = useRef<HTMLVideoElement>(null);
  const cleanupRef = useRef<() => void>(() => {});
  const active = useRef(false);
  const [phase, setPhase] = useState<"idle" | "starting" | "running" | "error">("idle");
  const [error, setError] = useState("");
  const [frame, setFrame] = useState<FaceFrame | null>(null);
  const [metrics, setMetrics] = useState({ fps: 0, latency: 0 });

  const stop = useCallback(() => {
    cleanupRef.current();
    active.current = false;
    setFrame(null);
    setMetrics({ fps: 0, latency: 0 });
    setPhase("idle");
    callbacks.current.onReset?.();
  }, []);

  const start = useCallback(async () => {
    if (active.current) return;
    active.current = true;
    let cancelled = false;
    let worker: Worker | undefined;
    let stream: MediaStream | undefined;
    let animation = 0;
    let watchdog: ReturnType<typeof setTimeout> | undefined;
    let startupTimer: ReturnType<typeof setTimeout> | undefined;
    const video = videoRef.current;
    const cleanup = () => {
      cancelled = true;
      active.current = false;
      cancelAnimationFrame(animation);
      clearTimeout(watchdog);
      clearTimeout(startupTimer);
      worker?.terminate();
      stream?.getTracks().forEach(track => track.stop());
      if (video) { video.pause(); video.srcObject = null; }
    };
    cleanupRef.current = cleanup;
    const fail = (cause: unknown) => {
      if (cancelled) return;
      cleanup();
      setFrame(null);
      setMetrics({ fps: 0, latency: 0 });
      setError(cause instanceof Error ? cause.message : "Không thể mở camera.");
      setPhase("error");
      callbacks.current.onReset?.();
    };
    setPhase("starting");
    callbacks.current.onReset?.();
    setError("");
    try {
      if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia || !video) {
        throw new Error("Camera cần localhost hoặc HTTPS và trình duyệt hỗ trợ webcam.");
      }
      startupTimer = setTimeout(() => fail(new Error("Khởi động quá lâu. Hãy kiểm tra quyền camera và thử lại.")), 60000);
      stream = await navigator.mediaDevices.getUserMedia({
        audio: false, video: { facingMode: "user", width: { ideal: 640 }, height: { ideal: 480 }, frameRate: { ideal: 30, max: 30 } },
      });
      if (cancelled) { stream.getTracks().forEach(track => track.stop()); return; }
      stream.getVideoTracks().forEach(track => track.addEventListener("ended", () => fail(new Error("Webcam đã ngắt kết nối.")), { once: true }));
      video.srcObject = stream;
      await video.play();
      if (cancelled) return;
      worker = new Worker(new URL("../infrastructure/face.worker.ts", import.meta.url));
      worker.onerror = () => fail(new Error("Không chạy được AI Worker. Hãy tắt camera và thử lại."));
      worker.onmessageerror = () => fail(new Error("Không đọc được kết quả từ Worker."));
      let busy = false;
      let lastVideoTime = -1;
      let count = 0;
      let intervalStart = performance.now();
      let fps = 0;
      let lastPaint = 0;
      let lastCapture = -Infinity;
      const send = (message: FaceRequest, transfer: Transferable[] = []) => worker?.postMessage(message, transfer);
      const tick = () => {
        if (cancelled) return;
        animation = requestAnimationFrame(tick);
        if (busy || video.readyState < 2 || video.currentTime === lastVideoTime || performance.now() - lastCapture < 1000 / 30) return;
        busy = true;
        lastVideoTime = video.currentTime;
        const capturedAt = performance.now();
        lastCapture = capturedAt;
        watchdog = setTimeout(() => fail(new Error("AI không phản hồi. Hãy thử lại.")), 15000);
        void createImageBitmap(video).then(bitmap => {
          if (cancelled) { bitmap.close(); return; }
          try { send({ type: "frame", bitmap, capturedAt }, [bitmap]); }
          catch (cause) { bitmap.close(); fail(cause); }
        }).catch(fail);
      };
      worker.onmessage = (event: MessageEvent<FaceResponse>) => {
        if (cancelled) return;
        const message = event.data;
        if (message.type === "error") { fail(new Error(message.message)); return; }
        if (message.type === "ready") {
          clearTimeout(startupTimer);
          setPhase("running");
          tick();
          return;
        }
        clearTimeout(watchdog);
        busy = false;
        const now = performance.now();
        callbacks.current.onFrame?.(message.frame);
        count++;
        if (now - intervalStart >= 1000) {
          fps = count * 1000 / (now - intervalStart);
          count = 0;
          intervalStart = now;
        }
        if (now - lastPaint >= 100 || message.frame.faces !== 1) {
          setFrame(message.frame);
          setMetrics({ fps, latency: now - message.frame.capturedAt });
          lastPaint = now;
        }
      };
      send({ type: "init", origin: window.location.origin });
    } catch (cause) { fail(cause); }
  }, []);

  useEffect(() => {
    const hide = () => { if (document.hidden) stop(); };
    document.addEventListener("visibilitychange", hide);
    window.addEventListener("pagehide", stop);
    return () => {
      document.removeEventListener("visibilitychange", hide);
      window.removeEventListener("pagehide", stop);
      cleanupRef.current();
    };
  }, [stop]);
  return { videoRef, phase, error, frame, metrics, start, stop };
}
