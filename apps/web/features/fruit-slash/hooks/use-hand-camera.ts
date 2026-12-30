"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { createHandCameraSession, type HandCameraSession, type HandCameraStatus } from "../cv/hand-camera-session";
import { NO_HAND, type HandPointerFrame } from "../cv/hand-pointer";

const IDLE: HandCameraStatus = { phase: "idle", message: "Camera đang tắt." };

export function useHandCamera(enabled: boolean, onFrame: (frame: HandPointerFrame) => void) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const sessionRef = useRef<HandCameraSession | null>(null);
  const frameRef = useRef(onFrame);
  frameRef.current = onFrame;
  const mounted = useRef(false);
  const trackingRef = useRef(false);
  const [status, setStatus] = useState(IDLE);
  const [tracking, setTracking] = useState(false);

  const stop = useCallback(() => {
    sessionRef.current?.stop();
    sessionRef.current = null;
    frameRef.current(NO_HAND);
    trackingRef.current = false;
    if (mounted.current) { setStatus(IDLE); setTracking(false); }
  }, []);

  const start = useCallback(() => {
    const video = videoRef.current;
    if (!enabled || !video || sessionRef.current || document.hidden) return;
    const session = createHandCameraSession(video, (frame) => {
      if (!mounted.current) return;
      frameRef.current(frame);
      const detected = Boolean(frame.cursor);
      if (trackingRef.current !== detected) {
        trackingRef.current = detected;
        setTracking(detected);
      }
    }, (next) => {
      if (!mounted.current) return;
      if (next.phase === "error") sessionRef.current = null;
      setStatus(next);
    });
    sessionRef.current = session;
    void session.start();
  }, [enabled]);

  const resetPointer = useCallback(() => sessionRef.current?.resetPointer(), []);

  useEffect(() => {
    mounted.current = true;
    const onVisibility = () => { if (document.hidden) stop(); };
    document.addEventListener("visibilitychange", onVisibility);
    window.addEventListener("pagehide", stop);
    return () => {
      mounted.current = false;
      document.removeEventListener("visibilitychange", onVisibility);
      window.removeEventListener("pagehide", stop);
      sessionRef.current?.stop();
      sessionRef.current = null;
    };
  }, [stop]);

  useEffect(() => { if (!enabled) stop(); }, [enabled, stop]);

  return { videoRef, status, tracking, start, stop, resetPointer };
}
