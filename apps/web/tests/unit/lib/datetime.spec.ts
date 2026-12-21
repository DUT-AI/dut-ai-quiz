import { test, expect } from "@playwright/test";
import {
  APP_TIMEZONE,
  formatDate,
  formatDateTime,
  formatTime,
  formatToLocalDatetime,
  isFutureServerDate,
  isPastServerDate,
  isReachedServerDate,
  localDatetimeToUtcIso,
  nowUtcIsoString,
  parseServerDate,
  parseServerTimestamp,
} from "../../../lib/datetime";

// Cố định timezone để assertion không phụ thuộc máy chạy test.
process.env.TZ = APP_TIMEZONE;

test.describe("parseServerDate", () => {
  test("chuỗi có Z được parse đúng UTC", () => {
    expect(parseServerDate("2026-12-20T10:00:00Z").toISOString()).toBe(
      "2026-12-20T10:00:00.000Z"
    );
  });

  test("chuỗi có offset +07:00 được parse theo offset, không cộng thêm", () => {
    expect(parseServerDate("2026-12-20T10:00:00+07:00").toISOString()).toBe(
      "2026-12-20T03:00:00.000Z"
    );
  });

  test("chuỗi thiếu offset được coi là UTC (không đính +07:00)", () => {
    expect(parseServerDate("2026-12-20T10:00:00").toISOString()).toBe(
      "2026-12-20T10:00:00.000Z"
    );
  });

  test("chuỗi dùng dấu cách thay cho T cũng được normalize", () => {
    expect(parseServerDate("2026-12-20 10:00:00").toISOString()).toBe(
      "2026-12-20T10:00:00.000Z"
    );
  });

  test("chuỗi rỗng hoặc invalid trả về Invalid Date", () => {
    expect(Number.isNaN(parseServerDate("").getTime())).toBe(true);
    expect(Number.isNaN(parseServerDate("   ").getTime())).toBe(true);
    expect(Number.isNaN(parseServerDate("not-a-date").getTime())).toBe(true);
  });
});

test.describe("parseServerTimestamp & comparison helpers", () => {
  const baseMs = Date.parse("2026-12-20T10:00:00Z");

  test("parseServerTimestamp trả về epoch ms hoặc 0 khi null/invalid", () => {
    expect(parseServerTimestamp("2026-12-20T10:00:00Z")).toBe(baseMs);
    expect(parseServerTimestamp("2026-12-20T10:00:00")).toBe(baseMs);
    expect(parseServerTimestamp(null)).toBe(0);
    expect(parseServerTimestamp(undefined)).toBe(0);
    expect(parseServerTimestamp("invalid")).toBe(0);
  });

  test("isPastServerDate, isReachedServerDate, isFutureServerDate so sánh chuẩn theo mốc nowMs", () => {
    expect(isPastServerDate("2026-12-20T09:59:59Z", baseMs)).toBe(true);
    expect(isPastServerDate("2026-12-20T10:00:00Z", baseMs)).toBe(false);
    expect(isPastServerDate(null, baseMs)).toBe(false);

    expect(isReachedServerDate("2026-12-20T10:00:00Z", baseMs)).toBe(true);
    expect(isReachedServerDate("2026-12-20T10:00:01Z", baseMs)).toBe(false);

    expect(isFutureServerDate("2026-12-20T10:00:01Z", baseMs)).toBe(true);
    expect(isFutureServerDate("2026-12-20T10:00:00Z", baseMs)).toBe(false);
  });
});

test.describe("localDatetimeToUtcIso & nowUtcIsoString", () => {
  test("localDatetimeToUtcIso chuyển giờ local Asia/Ho_Chi_Minh sang UTC ISO", () => {
    expect(localDatetimeToUtcIso("2026-12-20T17:00")).toBe(
      "2026-12-20T10:00:00.000Z"
    );
    expect(localDatetimeToUtcIso("")).toBeNull();
    expect(localDatetimeToUtcIso("   ")).toBeNull();
    expect(localDatetimeToUtcIso(null)).toBeNull();
    expect(localDatetimeToUtcIso("not-a-date")).toBeNull();
  });

  test("nowUtcIsoString trả về chuỗi ISO kết thúc bằng Z", () => {
    const iso = nowUtcIsoString();
    expect(iso.endsWith("Z")).toBe(true);
    expect(Number.isNaN(Date.parse(iso))).toBe(false);
  });
});

test.describe("formatToLocalDatetime", () => {
  test("convert UTC sang giờ địa phương cho input datetime-local", () => {
    // 10:00 UTC = 17:00 tại Asia/Ho_Chi_Minh
    expect(formatToLocalDatetime("2026-12-20T10:00:00Z")).toBe("2026-12-20T17:00");
  });

  test("nhận Date object dùng giờ local", () => {
    expect(formatToLocalDatetime(new Date(2026, 11, 20, 9, 5))).toBe(
      "2026-12-20T09:05"
    );
  });

  test("null/undefined/invalid trả về chuỗi rỗng", () => {
    expect(formatToLocalDatetime(null)).toBe("");
    expect(formatToLocalDatetime(undefined)).toBe("");
    expect(formatToLocalDatetime("not-a-date")).toBe("");
  });
});

test.describe("formatDateTime, formatDate, formatTime", () => {
  test("formatDateTime hiển thị theo Asia/Ho_Chi_Minh", () => {
    const formatted = formatDateTime("2026-12-20T10:00:00Z");
    // 10:00 UTC = 17:00 ICT
    expect(formatted).toContain("17:00");
    expect(formatted).toContain("2026");
  });

  test("chuỗi thiếu offset vẫn được hiểu là UTC", () => {
    const formatted = formatDateTime("2026-12-20T10:00:00");
    expect(formatted).toContain("17:00");
  });

  test("null/undefined dùng fallback, invalid trả về Lỗi ngày", () => {
    expect(formatDateTime(null)).toBe("Không giới hạn");
    expect(formatDateTime(undefined, "Chưa có")).toBe("Chưa có");
    expect(formatDateTime("not-a-date")).toBe("Lỗi ngày");
  });

  test("formatDate và formatTime định dạng đúng theo Asia/Ho_Chi_Minh", () => {
    // 2026-12-20T18:30:00Z -> 01:30 ngày 21/12/2026 tại Asia/Ho_Chi_Minh
    expect(
      formatDate("2026-12-20T18:30:00Z", {
        day: "2-digit",
        month: "2-digit",
        year: "numeric",
      })
    ).toBe("21/12/2026");
    expect(formatDate(null, undefined, "—")).toBe("—");

    expect(formatTime("2026-12-20T18:30:05Z")).toBe("01:30");
    expect(
      formatTime("2026-12-20T18:30:05Z", {
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
      })
    ).toBe("01:30:05");
    expect(formatTime("invalid", undefined, "--:--")).toBe("--:--");
  });
});
