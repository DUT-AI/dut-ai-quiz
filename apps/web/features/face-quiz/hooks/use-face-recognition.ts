"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { createFaceController } from "../application/face-controller";
import { defaultConfig, type Expression, type RecognitionConfig } from "../config/recognition";
import type { FaceFrame } from "../contracts/face-frame";
import { CONFIG_STORAGE_KEY, restoreStoredConfig, serializeConfig } from "../config/config-file";

export function useFaceRecognition(enabled: boolean, onConfirm?: (expression: Expression, capturedAt: number) => void) {
  const confirmation = useRef(onConfirm);
  confirmation.current = onConfirm;
  const acceptAfter = useRef(-Infinity);
  const [config, setConfig] = useState(defaultConfig);
  const controller = useRef<ReturnType<typeof createFaceController> | null>(null);
  if (!controller.current) controller.current = createFaceController(config);
  const [result, setResult] = useState(() => controller.current!.reset());
  const [history, setHistory] = useState<{ id: number; expression: Expression; time: string }[]>([]);
  const sequence = useRef(0);
  const timeout = useRef<ReturnType<typeof setTimeout>>();
  const enabledRef = useRef(enabled);
  enabledRef.current = enabled;
  const configRef = useRef(config);
  const [storageMessage, setStorageMessage] = useState("Đang đọc cấu hình đã lưu…");
  const reset = useCallback(() => {
    clearTimeout(timeout.current);
    acceptAfter.current = performance.now();
    setResult(controller.current!.reset());
  }, []);
  const onFrame = useCallback((frame: FaceFrame) => {
    if (!enabledRef.current || frame.capturedAt < acceptAfter.current) return;
    clearTimeout(timeout.current);
    const next = controller.current!.update(frame, performance.now());
    setResult(next);
    if (next.justConfirmed && next.candidate) {
      const entry = { id: ++sequence.current, expression: next.candidate, time: new Date().toLocaleTimeString("vi-VN") };
      setHistory(previous => [entry, ...previous].slice(0, 20));
      confirmation.current?.(next.candidate, frame.capturedAt);
    }
    timeout.current = setTimeout(() => {
      setResult(controller.current!.reset("Mất tín hiệu mới. Hãy thả lỏng và thử lại."));
    }, configRef.current.maxGapMs);
  }, []);
  const applyConfig = useCallback((next: RecognitionConfig) => {
    const replacement = createFaceController(next);
    clearTimeout(timeout.current);
    acceptAfter.current = performance.now();
    controller.current = replacement;
    configRef.current = next;
    setConfig(next);
    setResult(replacement.reset("Cấu hình đã đổi. Hãy thả lỏng để bắt đầu lại."));
  }, []);
  function changeConfig(next: RecognitionConfig) {
    const text = serializeConfig(next);
    applyConfig(next);
    try {
      localStorage.setItem(CONFIG_STORAGE_KEY, text);
      setStorageMessage("Đã lưu cấu hình trên trình duyệt này.");
    } catch {
      setStorageMessage("Cấu hình đã áp dụng nhưng trình duyệt không cho lưu. Hãy xuất JSON để giữ lại.");
    }
  }
  useEffect(() => {
    try {
      const saved = localStorage.getItem(CONFIG_STORAGE_KEY);
      if (saved === null) {
        setStorageMessage("Đang dùng cấu hình mặc định đã được kiểm thử.");
      } else {
        const restored = restoreStoredConfig(saved);
        applyConfig(restored.config);
        if (restored.migrated) {
          try { localStorage.setItem(CONFIG_STORAGE_KEY, serializeConfig(restored.config)); }
          catch {
            setStorageMessage("Đã khôi phục cấu hình nhưng trình duyệt không cho lưu bản cập nhật. Hãy xuất JSON để giữ lại.");
            return;
          }
        }
        setStorageMessage("Đã khôi phục cấu hình lưu trên trình duyệt này.");
      }
    } catch {
      setStorageMessage("Không đọc được cấu hình đã lưu. Đang dùng mặc định, bạn có thể nhập JSON hoặc chỉnh lại.");
    }
  }, [applyConfig]);
  useEffect(() => () => clearTimeout(timeout.current), []);
  useEffect(() => {
    if (!enabled) clearTimeout(timeout.current);
  }, [enabled]);
  return { config, result, history, storageMessage, onFrame, reset, changeConfig, clearHistory: () => setHistory([]) };
}
