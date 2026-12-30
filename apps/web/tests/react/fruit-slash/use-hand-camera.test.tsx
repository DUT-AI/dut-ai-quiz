import { act, renderHook } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createHandCameraSession } from "../../../features/fruit-slash/cv/hand-camera-session";
import { useHandCamera } from "../../../features/fruit-slash/hooks/use-hand-camera";

vi.mock("../../../features/fruit-slash/cv/hand-camera-session", () => ({ createHandCameraSession: vi.fn() }));

function setup() {
  const onFrame = vi.fn();
  const stop = vi.fn();
  const start = vi.fn(async () => {});
  const resetPointer = vi.fn();
  vi.mocked(createHandCameraSession).mockReturnValue({ start, stop, resetPointer });
  const hook = renderHook(({ enabled }) => useHandCamera(enabled, onFrame), { initialProps: { enabled: true } });
  Object.defineProperty(hook.result.current.videoRef, "current", { value: document.createElement("video"), writable: true });
  return { ...hook, onFrame, stop, start };
}

describe("hand camera React lifecycle", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    Object.defineProperty(document, "hidden", { value: false, configurable: true });
  });

  it("never starts without an explicit activation and ignores duplicate starts", () => {
    const f = setup();
    expect(createHandCameraSession).not.toHaveBeenCalled();
    act(() => { f.result.current.start(); f.result.current.start(); });
    expect(f.start).toHaveBeenCalledOnce();
    f.unmount();
    expect(f.stop).toHaveBeenCalledOnce();
  });

  it("hiding the tab stops capture; showing the tab does not silently restart it", () => {
    const f = setup();
    act(() => { f.result.current.start(); });
    act(() => {
      Object.defineProperty(document, "hidden", { value: true, configurable: true });
      document.dispatchEvent(new Event("visibilitychange"));
    });
    expect(f.stop).toHaveBeenCalledOnce();
    act(() => {
      Object.defineProperty(document, "hidden", { value: false, configurable: true });
      document.dispatchEvent(new Event("visibilitychange"));
    });
    expect(f.start).toHaveBeenCalledOnce();
    f.unmount();
  });

  it("completion and page exit release the camera", () => {
    const f = setup();
    act(() => { f.result.current.start(); });
    f.rerender({ enabled: false });
    expect(f.stop).toHaveBeenCalledOnce();
    f.unmount();

    const other = setup();
    act(() => { other.result.current.start(); });
    act(() => { window.dispatchEvent(new Event("pagehide")); });
    expect(other.stop).toHaveBeenCalledOnce();
    other.unmount();
  });

  it("stale frame callbacks cannot update the game after unmount", () => {
    const f = setup();
    act(() => { f.result.current.start(); });
    const frameCallback = vi.mocked(createHandCameraSession).mock.calls[0][1];
    f.unmount();
    frameCallback({ cursor: { x: 200, y: 300 }, slash: null });
    expect(f.onFrame).not.toHaveBeenCalled();
  });
});
