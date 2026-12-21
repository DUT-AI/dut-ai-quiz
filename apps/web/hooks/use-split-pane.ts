"use client";

import { useCallback, useEffect, useRef, useState } from "react";

interface UseSplitPaneOptions {
  initialWidth?: number;
  minWidth?: number;
  maxWidth?: number;
  desktopBreakpoint?: number;
}

export function useSplitPane({
  initialWidth = 55,
  minWidth = 20,
  maxWidth = 80,
  desktopBreakpoint = 1024,
}: UseSplitPaneOptions = {}) {
  const [editorWidth, setEditorWidth] = useState<number>(initialWidth);
  const [isDragging, setIsDragging] = useState(false);
  const [isDesktop, setIsDesktop] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const updateDesktop = () => setIsDesktop(window.innerWidth >= desktopBreakpoint);
    updateDesktop();
    window.addEventListener("resize", updateDesktop);
    return () => window.removeEventListener("resize", updateDesktop);
  }, [desktopBreakpoint]);

  const startResize = useCallback((e: React.MouseEvent | React.TouchEvent) => {
    e.preventDefault();
    setIsDragging(true);
  }, []);

  useEffect(() => {
    if (!isDragging) return;

    const handleMove = (clientX: number) => {
      if (!containerRef.current) return;
      const rect = containerRef.current.getBoundingClientRect();
      const relativeX = clientX - rect.left;
      const percentage = (relativeX / rect.width) * 100;
      setEditorWidth(Math.max(minWidth, Math.min(maxWidth, percentage)));
    };

    const onMouseMove = (e: MouseEvent) => handleMove(e.clientX);
    const onTouchMove = (e: TouchEvent) => {
      if (e.touches[0]) handleMove(e.touches[0].clientX);
    };
    const stopResize = () => setIsDragging(false);

    document.addEventListener("mousemove", onMouseMove);
    document.addEventListener("mouseup", stopResize);
    document.addEventListener("touchmove", onTouchMove);
    document.addEventListener("touchend", stopResize);

    return () => {
      document.removeEventListener("mousemove", onMouseMove);
      document.removeEventListener("mouseup", stopResize);
      document.removeEventListener("touchmove", onTouchMove);
      document.removeEventListener("touchend", stopResize);
    };
  }, [isDragging, minWidth, maxWidth]);

  return {
    containerRef,
    editorWidth,
    isDragging,
    isDesktop,
    startResize,
  };
}
