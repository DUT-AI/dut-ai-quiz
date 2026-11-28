"use client";

import { useCallback, useEffect, useRef, useState } from "react";

/** Owns presentation mode only; camera, questions and game state stay separate. */
export function useMotionPlayMode() {
  const [isPlaying, setIsPlaying] = useState(false);
  const playingRef = useRef(false);
  const ownsFullscreen = useRef(false);
  const enteredFullscreen = useRef(false);

  const exitOwnedFullscreen = useCallback(() => {
    if (ownsFullscreen.current && document.fullscreenElement === document.documentElement) {
      ownsFullscreen.current = false;
      enteredFullscreen.current = false;
      void document.exitFullscreen().catch(() => undefined);
    }
    // If entry is pending, keep ownership so its completion can exit it.
  }, []);

  const changePlayMode = useCallback((open: boolean) => {
    playingRef.current = open;
    setIsPlaying(open);
    if (!open) {
      exitOwnedFullscreen();
      return;
    }

    // The dialog still fills the viewport if native fullscreen is unavailable.
    if (ownsFullscreen.current || document.fullscreenElement || !document.fullscreenEnabled ||
      typeof document.documentElement.requestFullscreen !== "function") return;

    ownsFullscreen.current = true;
    enteredFullscreen.current = false;
    try {
      void document.documentElement.requestFullscreen().then(() => {
        // Closing or leaving the page may happen before the browser accepts.
        if (!playingRef.current) exitOwnedFullscreen();
      }).catch(() => { ownsFullscreen.current = false; });
    } catch {
      ownsFullscreen.current = false;
    }
  }, [exitOwnedFullscreen]);

  useEffect(() => {
    const onFullscreenChange = () => {
      if (ownsFullscreen.current && document.fullscreenElement === document.documentElement) {
        enteredFullscreen.current = true;
      } else if (ownsFullscreen.current && enteredFullscreen.current && !document.fullscreenElement) {
        ownsFullscreen.current = false;
        enteredFullscreen.current = false;
        playingRef.current = false;
        setIsPlaying(false);
      }
    };
    document.addEventListener("fullscreenchange", onFullscreenChange);
    return () => {
      document.removeEventListener("fullscreenchange", onFullscreenChange);
      playingRef.current = false;
      exitOwnedFullscreen();
    };
  }, [exitOwnedFullscreen]);

  return { isPlaying, changePlayMode };
}
