"use client";

type StorageKind = "local" | "session";

function getStorage(kind: StorageKind = "local"): Storage | null {
  if (typeof window === "undefined") return null;
  try {
    return kind === "session" ? window.sessionStorage : window.localStorage;
  } catch {
    return null;
  }
}

export function readStorageString(
  key: string,
  kind: StorageKind = "local"
): string | null {
  const storage = getStorage(kind);
  if (!storage) return null;
  try {
    return storage.getItem(key);
  } catch {
    return null;
  }
}

export function writeStorageString(
  key: string,
  value: string,
  kind: StorageKind = "local"
): void {
  const storage = getStorage(kind);
  if (!storage) return;
  try {
    storage.setItem(key, value);
  } catch {
    /* ignore quota / privacy mode errors */
  }
}

export function removeStorageKey(
  key: string,
  kind: StorageKind = "local"
): void {
  const storage = getStorage(kind);
  if (!storage) return;
  try {
    storage.removeItem(key);
  } catch {
    /* ignore */
  }
}

export function readStorageBoolean(
  key: string,
  fallback = false,
  kind: StorageKind = "local"
): boolean {
  const raw = readStorageString(key, kind);
  if (raw === null) return fallback;
  return raw === "true";
}

export function writeStorageBoolean(
  key: string,
  value: boolean,
  kind: StorageKind = "local"
): void {
  writeStorageString(key, String(value), kind);
}

export function readStorageJson<T>(
  key: string,
  kind: StorageKind = "local"
): T | null {
  const raw = readStorageString(key, kind);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as T;
  } catch {
    return null;
  }
}

export function writeStorageJson<T>(
  key: string,
  value: T,
  kind: StorageKind = "local"
): void {
  writeStorageString(key, JSON.stringify(value), kind);
}

export function clearStorageByPrefix(
  prefix: string,
  kind: StorageKind = "local"
): void {
  const storage = getStorage(kind);
  if (!storage) return;
  try {
    const keysToRemove: string[] = [];
    for (let i = 0; i < storage.length; i++) {
      const key = storage.key(i);
      if (key && key.startsWith(prefix)) {
        keysToRemove.push(key);
      }
    }
    for (const key of keysToRemove) {
      storage.removeItem(key);
    }
  } catch {
    /* ignore */
  }
}
