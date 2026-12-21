export const APP_TIMEZONE = "Asia/Ho_Chi_Minh";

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

  const normalized = trimmed.includes(" ") && !trimmed.includes("T")
    ? trimmed.replace(" ", "T")
    : trimmed;

  if (HAS_TZ_OFFSET_RE.test(normalized)) {
    return new Date(normalized);
  }
  return new Date(`${normalized}Z`);
}

/**
 * Format a Date or backend ISO string for `<input type="datetime-local">`
 * (`YYYY-MM-DDTHH:mm`) using the browser's local timezone.
 */
export function formatToLocalDatetime(date: Date | string | null | undefined): string {
  if (!date) return "";
  const d = typeof date === "string" ? parseServerDate(date) : date;
  if (Number.isNaN(d.getTime())) return "";

  const year = d.getFullYear();
  const month = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  const hours = String(d.getHours()).padStart(2, "0");
  const minutes = String(d.getMinutes()).padStart(2, "0");

  return `${year}-${month}-${day}T${hours}:${minutes}`;
}

/**
 * Format a backend ISO timestamp for display in Vietnam time (`Asia/Ho_Chi_Minh`).
 */
export function formatDateTime(
  isoString?: string | null,
  fallback = "Không giới hạn"
): string {
  if (!isoString) return fallback;
  const date = parseServerDate(isoString);
  if (Number.isNaN(date.getTime())) return "Lỗi ngày";

  return date.toLocaleString("vi-VN", {
    timeZone: APP_TIMEZONE,
    hour: "2-digit",
    minute: "2-digit",
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  });
}
