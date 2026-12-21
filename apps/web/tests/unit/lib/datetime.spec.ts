import { test, expect } from "@playwright/test";
import {
  APP_TIMEZONE,
  formatDateTime,
  formatToLocalDatetime,
  parseServerDate,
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

test.describe("formatDateTime", () => {
  test("hiển thị theo Asia/Ho_Chi_Minh", () => {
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
});
