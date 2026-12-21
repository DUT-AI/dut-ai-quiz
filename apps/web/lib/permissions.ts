import type { Schema } from "@/types/api";

export type UserRoleSource =
  | Pick<Schema<"MeProfileDTO">, "role_names" | "quiz_role">
  | null
  | undefined;

export enum AppRole {
  ADMIN = "ADMIN",
  SUB_ADMIN = "SUB_ADMIN",
  EDUCATOR = "EDUCATOR",
  PROJECT_DEVELOPER = "PROJECT_DEVELOPER",
  LEADER = "LEADER",
  TEAMMATE = "TEAMMATE",
  STUDENT = "STUDENT",
  MENTOR = "MENTOR",
  TRAINER = "TRAINER",
  HR = "HR",
}

/**
 * Chuẩn hóa tên role từ backend (hỗ trợ "Sub-Admin", "Project Developer", "admin", "EDUCATOR", v.v.)
 * thành định dạng chuẩn SNAKE_UPPERCASE (e.g. SUB_ADMIN, PROJECT_DEVELOPER, ADMIN).
 */
export function normalizeRole(roleName?: string | null): string {
  if (!roleName) return "";
  return roleName
    .trim()
    .toUpperCase()
    .replace(/[\s-]+/g, "_");
}

/**
 * Lấy danh sách roles đã được chuẩn hóa từ object user
 */
export function getUserNormalizedRoles(user: UserRoleSource): string[] {
  if (!user) return [];
  const rawRoles: string[] = [
    ...(Array.isArray(user?.role_names) ? user.role_names : []),
    user?.quiz_role || "",
  ];
  return Array.from(
    new Set(
      rawRoles
        .map(normalizeRole)
        .filter((r): r is string => Boolean(r) && r.length > 0)
    )
  );
}

/**
 * Kiểm tra xem user có ít nhất một trong các role được chỉ định không
 */
export function hasAnyRole(user: UserRoleSource, allowedRoles: (AppRole | string)[]): boolean {
  if (!user) return false;
  const userRoles = getUserNormalizedRoles(user);
  if (userRoles.includes(AppRole.ADMIN)) return true; // Admin luôn có toàn quyền

  const normalizedAllowed = allowedRoles.map(normalizeRole);
  return userRoles.some((role) => normalizedAllowed.includes(role));
}

/**
 * Kiểm tra quyền sở hữu (Chỉ Owner hoặc Admin)
 */
export type OwnerCheckUser =
  | (NonNullable<UserRoleSource> & { id?: number | string | null })
  | null
  | undefined;

export function isOwnerOrAdmin(user: OwnerCheckUser, ownerId?: number | null): boolean {
  if (!user) return false;
  const userRoles = getUserNormalizedRoles(user);
  if (
    userRoles.includes(AppRole.ADMIN) ||
    userRoles.includes("ADMIN") ||
    String(user?.quiz_role || "").toLowerCase() === "admin" ||
    (Array.isArray(user?.role_names) &&
      user.role_names.some((r: string) => String(r).toLowerCase() === "admin"))
  ) {
    return true;
  }
  if (ownerId === undefined || ownerId === null) return false;
  return Number(user.id) === Number(ownerId);
}
