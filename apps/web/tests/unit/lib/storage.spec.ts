import { test, expect } from "@playwright/test";
import {
  clearStorageByPrefix,
  readStorageBoolean,
  readStorageJson,
  readStorageString,
  removeStorageKey,
  writeStorageBoolean,
  writeStorageJson,
  writeStorageString,
} from "../../../lib/storage";

class MemoryStorage implements Storage {
  private data = new Map<string, string>();

  get length(): number {
    return this.data.size;
  }

  clear(): void {
    this.data.clear();
  }

  getItem(key: string): string | null {
    return this.data.has(key) ? this.data.get(key)! : null;
  }

  key(index: number): string | null {
    return Array.from(this.data.keys())[index] ?? null;
  }

  removeItem(key: string): void {
    this.data.delete(key);
  }

  setItem(key: string, value: string): void {
    this.data.set(key, String(value));
  }
}

let localStorageMock: MemoryStorage;
let sessionStorageMock: MemoryStorage;

function setWindow(storage: { localStorage: Storage; sessionStorage: Storage }) {
  Object.defineProperty(globalThis, "window", {
    value: storage,
    configurable: true,
    writable: true,
  });
}

function unsetWindow() {
  delete (globalThis as { window?: unknown }).window;
}

test.beforeEach(() => {
  localStorageMock = new MemoryStorage();
  sessionStorageMock = new MemoryStorage();
  setWindow({ localStorage: localStorageMock, sessionStorage: sessionStorageMock });
});

test.afterEach(() => {
  unsetWindow();
});

test.describe("read/write string & boolean", () => {
  test("write rồi read string ở localStorage", () => {
    writeStorageString("token", "abc");
    expect(readStorageString("token")).toBe("abc");
    expect(localStorageMock.getItem("token")).toBe("abc");
  });

  test("sessionStorage tách biệt với localStorage", () => {
    writeStorageString("key", "local-value", "local");
    writeStorageString("key", "session-value", "session");
    expect(readStorageString("key", "local")).toBe("local-value");
    expect(readStorageString("key", "session")).toBe("session-value");
  });

  test("read thiếu key trả về null", () => {
    expect(readStorageString("missing")).toBeNull();
  });

  test("boolean: fallback khi thiếu, đúng khi đã ghi", () => {
    expect(readStorageBoolean("flag", true)).toBe(true);
    writeStorageBoolean("flag", false);
    expect(readStorageBoolean("flag", true)).toBe(false);
    writeStorageBoolean("flag", true);
    expect(readStorageBoolean("flag", false)).toBe(true);
  });
});

test.describe("JSON helpers", () => {
  test("roundtrip object", () => {
    writeStorageJson("user", { id: 1, name: "An" });
    expect(readStorageJson<{ id: number; name: string }>("user")).toEqual({
      id: 1,
      name: "An",
    });
  });

  test("JSON invalid hoặc thiếu trả về null", () => {
    localStorageMock.setItem("broken", "{not json");
    expect(readStorageJson("broken")).toBeNull();
    expect(readStorageJson("missing")).toBeNull();
  });
});

test.describe("remove & clear by prefix", () => {
  test("removeStorageKey xoá đúng key", () => {
    writeStorageString("a", "1");
    removeStorageKey("a");
    expect(readStorageString("a")).toBeNull();
  });

  test("clearStorageByPrefix chỉ xoá key cùng prefix", () => {
    writeStorageString("auth.token", "t");
    writeStorageString("auth.user", "u");
    writeStorageString("other.key", "k");
    clearStorageByPrefix("auth.");
    expect(readStorageString("auth.token")).toBeNull();
    expect(readStorageString("auth.user")).toBeNull();
    expect(readStorageString("other.key")).toBe("k");
  });
});

test.describe("SSR / storage bị chặn", () => {
  test("không có window (SSR) thì read trả null, write không throw", () => {
    unsetWindow();
    expect(readStorageString("token")).toBeNull();
    expect(readStorageJson("token")).toBeNull();
    expect(() => writeStorageString("token", "abc")).not.toThrow();
    expect(() => removeStorageKey("token")).not.toThrow();
    expect(() => clearStorageByPrefix("auth.")).not.toThrow();
  });

  test("storage ném exception thì các helper vẫn an toàn", () => {
    const throwing = new MemoryStorage();
    throwing.getItem = () => {
      throw new Error("blocked");
    };
    throwing.setItem = () => {
      throw new Error("quota");
    };
    setWindow({ localStorage: throwing, sessionStorage: new MemoryStorage() });
    expect(readStorageString("token")).toBeNull();
    expect(() => writeStorageString("token", "abc")).not.toThrow();
    expect(readStorageBoolean("token", true)).toBe(true);
  });
});
