"use client";

import { useCallback, useEffect, useState, useSyncExternalStore } from "react";
import { createMotionCameraSession, EMPTY_CAMERA, type MotionCameraSession } from "../application/motion-camera-session";

const subscribeIdle = () => () => {};
const getIdleSnapshot = () => EMPTY_CAMERA;

export function useMotionCamera() {
  const [session, setSession] = useState<MotionCameraSession | null>(null);
  useEffect(() => {
    const instance = createMotionCameraSession(async () => {
      if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) {
        throw new Error("Camera cần HTTPS hoặc localhost và trình duyệt hỗ trợ truy cập camera.");
      }
      // Concrete infrastructure is composed here and loaded only on user action.
      const { createBrowserPoseEngine } = await import("../cv");
      return createBrowserPoseEngine();
    });
    setSession(instance);
    const onVisibility = () => { if (document.hidden) instance.close(); };
    const onPageHide = () => instance.close();
    document.addEventListener("visibilitychange", onVisibility);
    window.addEventListener("pagehide", onPageHide);
    return () => {
      document.removeEventListener("visibilitychange", onVisibility);
      window.removeEventListener("pagehide", onPageHide);
      instance.dispose();
    };
  }, []);

  const snapshot = useSyncExternalStore(session?.subscribe ?? subscribeIdle, session?.getSnapshot ?? getIdleSnapshot, getIdleSnapshot);
  const start = useCallback((video: HTMLVideoElement) => { void session?.start(video); }, [session]);
  const close = useCallback(() => session?.close(), [session]);
  return { ...snapshot, start, close };
}

export type MotionCameraBinding = ReturnType<typeof useMotionCamera>;
