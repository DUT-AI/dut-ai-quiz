import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { useCountdown } from "../../../hooks/use-countdown";

describe("useCountdown", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2026-12-20T10:00:00Z"));
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("null expiresAt thì remaining = 0 và không expired", () => {
    const { result } = renderHook(() => useCountdown(null));
    expect(result.current.remaining).toBe(0);
    expect(result.current.isExpired).toBe(false);
    expect(result.current.display).toBe("00:00");
  });

  it("đếm ngược mỗi giây và format MM:SS", () => {
    const expiresAt = new Date(Date.now() + 65_000).toISOString();
    const { result } = renderHook(() => useCountdown(expiresAt));

    expect(result.current.remaining).toBe(65);
    expect(result.current.display).toBe("01:05");
    expect(result.current.isWarning).toBe(false);

    act(() => {
      vi.advanceTimersByTime(1000);
    });
    expect(result.current.remaining).toBe(64);
    expect(result.current.display).toBe("01:04");
  });

  it("cờ isWarning / isCritical / isExpired đúng ngưỡng", () => {
    const expiresAt = new Date(Date.now() + 5_000).toISOString();
    const { result } = renderHook(() => useCountdown(expiresAt));

    expect(result.current.isCritical).toBe(true);
    expect(result.current.isWarning).toBe(true);
    expect(result.current.isExpired).toBe(false);

    act(() => {
      vi.advanceTimersByTime(5_000);
    });
    expect(result.current.remaining).toBe(0);
    expect(result.current.isExpired).toBe(true);
    expect(result.current.isCritical).toBe(false);
  });
});
