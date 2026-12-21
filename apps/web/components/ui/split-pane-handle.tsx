"use client";

import React from "react";

interface SplitPaneHandleProps {
  isDragging: boolean;
  onStartResize: (e: React.MouseEvent | React.TouchEvent) => void;
}

export function SplitPaneHandle({
  isDragging,
  onStartResize,
}: SplitPaneHandleProps) {
  return (
    <div
      onMouseDown={onStartResize}
      onTouchStart={onStartResize}
      className={`hidden lg:flex items-center justify-center w-1.5 hover:w-2 cursor-col-resize hover:bg-primary/30 transition-all select-none relative z-30 bg-gray-100/50 dark:bg-white/10 ${
        isDragging ? "bg-primary/50 w-2" : ""
      }`}
    >
      <div className="absolute top-1/2 -translate-y-1/2 w-5 h-12 bg-white dark:bg-navy-blue border border-gray-200 dark:border-white/10 rounded-full flex flex-col gap-0.5 items-center justify-center shadow-lg transition-transform hover:scale-110 active:scale-95 group z-40">
        <span className="w-1 h-3 bg-gray-400 dark:bg-white/30 rounded-full" />
        <span className="w-1 h-3 bg-gray-400 dark:bg-white/30 rounded-full" />
      </div>
    </div>
  );
}
