export const APP_TIMEZONE = "Asia/Ho_Chi_Minh";
export const APP_LOCALE = "vi-VN";

const HAS_TZ_OFFSET_RE = /(?:[zZ]|[+-]\d{2}:?\d{2})$/;

/**
 * Parse a datetime string returned by the backend (UTC `TIMESTAMPTZ`).
 * Strings that already include a timezone offset (`Z`, `+00:00`, etc.) are
 * parsed as-is. Naive ISO strings without an offset are treated as UTC
 * (matching the backend UTC migration) rather than appending `+07:00`.
 */
export function parseServerDate(dateStr: string): Date {
  if (!dateStr) return new Date(NaN);
  const trimmed = dateStr.trim();
  if (!trimmed) return new Date(NaN);

  const normalized =
    trimmed.includes(" ") && !trimmed.includes("T")
      ? trimmed.replace(" ", "T")
      : trimmed;

  if (HAS_TZ_OFFSET_RE.test(normalized)) {
    return new Date(normalized);
  }
  return new Date(`${normalized}Z`);
}

function toValidDate(value?: Date | string | null): Date | null {
  if (!value) return null;
  const date = typeof value === "string" ? parseServerDate(value) : value;
  return Number.isNaN(date.getTime()) ? null : date;
}

/**
 * Parse a backend UTC timestamp into epoch milliseconds (returns `0` if invalid/missing).
 */
export function parseServerTimestamp(dateStr?: string | null): number {
  const date = toValidDate(dateStr);
  return date ? date.getTime() : 0;
}

/**
 * Return the current timestamp as a UTC ISO-8601 string (for telemetry/client_ts payloads).
 */
export function nowUtcIsoString(): string {
  return new Date().toISOString();
}

/**
 * Convert a `<input type="datetime-local">` value (browser local time) to a UTC ISO string
 * for backend submission. Returns `null` if empty or invalid.
 */
export function localDatetimeToUtcIso(localValue?: string | null): string | null {
  if (!localValue || !localValue.trim()) return null;
  const parsed = new Date(localValue);
  return Number.isNaN(parsed.getTime()) ? null : parsed.toISOString();
}

/**
 * Check whether a backend UTC timestamp is strictly in the past (`< nowMs`).
 */
export function isPastServerDate(dateStr?: string | null, nowMs = Date.now()): boolean {
  const date = toValidDate(dateStr);
  return date ? date.getTime() < nowMs : false;
}

/**
 * Check whether a backend UTC timestamp has been reached (`<= nowMs`).
 */
export function isReachedServerDate(dateStr?: string | null, nowMs = Date.now()): boolean {
  const date = toValidDate(dateStr);
  return date ? date.getTime() <= nowMs : false;
}

/**
 * Check whether a backend UTC timestamp is strictly in the future (`> nowMs`).
 */
export function isFutureServerDate(dateStr?: string | null, nowMs = Date.now()): boolean {
  const date = toValidDate(dateStr);
  return date ? date.getTime() > nowMs : false;
}

/**
 * Format a Date or backend ISO string for `<input type="datetime-local">`
 * (`YYYY-MM-DDTHH:mm`) using the browser's local timezone.
 */
export function formatToLocalDatetime(date: Date | string | null | undefined): string {
  const d = toValidDate(date);
  if (!d) return "";

  const year = d.getFullYear();
  const month = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  const hours = String(d.getHours()).padStart(2, "0");
  const minutes = String(d.getMinutes()).padStart(2, "0");

  return `${year}-${month}-${day}T${hours}:${minutes}`;
}

/**
 * Format a backend ISO timestamp or Date for display in Vietnam time (`Asia/Ho_Chi_Minh`).
 */
export function formatDateTime(
  value?: Date | string | null,
  fallback = "Không giới hạn",
  options?: Intl.DateTimeFormatOptions
): string {
  if (!value) return fallback;
  const date = toValidDate(value);
  if (!date) return "Lỗi ngày";

  return date.toLocaleString(APP_LOCALE, {
    timeZone: APP_TIMEZONE,
    hour: "2-digit",
    minute: "2-digit",
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    ...options,
  });
}

/**
 * Format only the date part in Vietnam time (`Asia/Ho_Chi_Minh`).
 */
export function formatDate(
  value?: Date | string | null,
  options?: Intl.DateTimeFormatOptions,
  fallback = ""
): string {
  if (!value) return fallback;
  const date = toValidDate(value);
  if (!date) return fallback;

  return date.toLocaleDateString(APP_LOCALE, {
    timeZone: APP_TIMEZONE,
    ...options,
  });
}

/**
 * Format only the time part in Vietnam time (`Asia/Ho_Chi_Minh`).
 */
export function formatTime(
  value?: Date | string | null,
  options?: Intl.DateTimeFormatOptions,
  fallback = ""
): string {
  if (!value) return fallback;
  const date = toValidDate(value);
  if (!date) return fallback;

  return date.toLocaleTimeString(APP_LOCALE, {
    timeZone: APP_TIMEZONE,
    hour: "2-digit",
    minute: "2-digit",
    ...options,
  });
}
