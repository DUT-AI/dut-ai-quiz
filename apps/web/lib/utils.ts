import { type ClassValue, clsx } from "clsx"
import { twMerge } from "tailwind-merge"

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export const backgroundColors: { [key: string]: string } = {
  HTML: "#FFF1E9",
  CSS: "#E0FDEF",
  JavaScript: "#EBF0FF",
  Accessibility: "#F6E7FF",
};

const TINTS = ["#FFF1E9", "#E0FDEF", "#EBF0FF", "#F6E7FF"];

/** Màu nền ô icon cho tiêu đề bất kỳ (đề từ API). */
export function tintForTitle(title: string): string {
  let h = 0;
  for (let i = 0; i < title.length; i++) h = (h + title.charCodeAt(i) * (i + 1)) % 997;
  return TINTS[h % TINTS.length];
}

export {
  APP_TIMEZONE,
  APP_LOCALE,
  parseServerDate,
  parseServerTimestamp,
  nowUtcIsoString,
  localDatetimeToUtcIso,
  isPastServerDate,
  isReachedServerDate,
  isFutureServerDate,
  formatToLocalDatetime,
  formatDateTime,
  formatDate,
  formatTime,
} from "./datetime";

/** 
 * Chuyển mode tham gia hackathon sang nhãn tiếng Việt tương ứng.
 */
export function getParticipationModeLabel(mode: string): string {
  switch (mode) {
    case "individual":
      return "Cá nhân";
    case "team":
      return "Đội nhóm";
    case "both":
    default:
      return "Cá nhân & Đội nhóm";
  }
}

/** Return true for image URLs that Next.js Image Optimization cannot safely proxy. */
export function isUnoptimizableImageSrc(src: string): boolean {
  const value = src.trim().toLowerCase();
  if (!value || value.startsWith("//")) return true;
  if (
    !value.startsWith("/") &&
    !value.startsWith("http://") &&
    !value.startsWith("https://")
  ) {
    return true;
  }
  const cleanUrl = value.split(/[?#]/)[0];
  return cleanUrl.endsWith(".svg");
}

