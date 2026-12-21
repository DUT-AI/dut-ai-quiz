"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { apiGet, apiPostJson, getErrorMessage, getErrorStatus } from "@/lib/api";
import { AppRole, getUserNormalizedRoles, hasAnyRole } from "@/lib/permissions";
import { clearStorageByPrefix } from "@/lib/storage";
import type { Schema } from "@/types/api";

export type AuthUser = Schema<"MeProfileDTO">;
export type MeResponse = Schema<"MeResponseDTO">;

interface AuthActionResponse {
  is_success?: boolean;
}

export interface UserContextType {
  user: AuthUser | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  authError: string | null;
  login: (email: string, password: string) => Promise<boolean>;
  logout: () => Promise<void>;
  refresh: () => Promise<void>;
  roles: string[];
  isAdmin: boolean;
  isSubAdmin: boolean;
  isMentor: boolean;
  isTrainer: boolean;
  isEducator: boolean;
  isProjectDeveloper: boolean;
  isLeader: boolean;
  isTeammate: boolean;
  isHR: boolean;
  isGuest: boolean;
  canManage: boolean;
  canManageLessons: boolean;
  canManageExams: boolean;
  canManageHomeworks: boolean;
  canManageQuestions: boolean;
  canManageHackathons: boolean;
  canManageStats: boolean;
  hasRole: (role: AppRole | string) => boolean;
  hasAnyRole: (roles: (AppRole | string)[]) => boolean;
}

const AuthContext = createContext<UserContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [authError, setAuthError] = useState<string | null>(null);

  const fetchUser = async () => {
    const retryDelaysMs = [500, 1500];
    setIsLoading(true);
    setAuthError(null);

    try {
      for (let attempt = 0; attempt <= retryDelaysMs.length; attempt++) {
        try {
          const res = await apiGet<MeResponse>("/api/v1/me");
          if (res.is_success && res.data) {
            setUser(res.data);
          } else {
            setUser(null);
          }
          return;
        } catch (error: unknown) {
          const status = getErrorStatus(error);
          const isTransient = status === 0 || status >= 500;
          if (!isTransient) {
            setUser(null);
            return;
          }
          if (attempt < retryDelaysMs.length) {
            await new Promise((resolve) =>
              setTimeout(resolve, retryDelaysMs[attempt])
            );
            continue;
          }
          setUser(null);
          setAuthError(
            getErrorMessage(error, "Không thể kết nối tới máy chủ")
          );
        }
      }
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchUser();
  }, []);

  const login = async (email: string, password: string): Promise<boolean> => {
    try {
      const res = await apiPostJson<AuthActionResponse>("/api/v1/auth/login", {
        email,
        password,
      });
      if (res.is_success) {
        await fetchUser();
        return true;
      }
      return false;
    } catch {
      return false;
    }
  };

  const logout = async () => {
    try {
      await apiPostJson<AuthActionResponse>("/api/v1/auth/logout", {});
    } finally {
      clearStorageByPrefix("practice_progress_", "session");
      clearStorageByPrefix("practice_progress_", "local");
      setUser(null);
      router.push("/login");
    }
  };

  const roles = getUserNormalizedRoles(user);

  const isAdmin = roles.includes(AppRole.ADMIN);
  const isSubAdmin = roles.includes(AppRole.SUB_ADMIN);
  const isEducator = roles.includes(AppRole.EDUCATOR);
  const isProjectDeveloper = roles.includes(AppRole.PROJECT_DEVELOPER);
  const isLeader = roles.includes(AppRole.LEADER);
  const isMentor = roles.includes(AppRole.MENTOR);
  const isTrainer = roles.includes(AppRole.TRAINER);
  const isHR = roles.includes(AppRole.HR);
  const isTeammate =
    roles.includes(AppRole.TEAMMATE) ||
    roles.includes(AppRole.STUDENT) ||
    isLeader ||
    isMentor ||
    isTrainer;

  const isGuest =
    !isAdmin &&
    !isSubAdmin &&
    !isProjectDeveloper &&
    !isEducator &&
    !isTeammate &&
    !isHR;

  const canManageLessons = isAdmin || isEducator;
  const canManageHomeworks = isAdmin || isEducator;
  const canManageQuestions = isAdmin || isEducator;
  const canManageExams = isAdmin || isSubAdmin;
  const canManageHackathons = isAdmin || isProjectDeveloper;
  const canManageStats = isAdmin || isSubAdmin || isEducator;
  const canManage =
    canManageLessons ||
    canManageExams ||
    canManageHackathons ||
    canManageStats;

  const checkHasRole = (role: AppRole | string) => {
    return hasAnyRole(user, [role]);
  };

  const checkHasAnyRole = (allowedRoles: (AppRole | string)[]) => {
    return hasAnyRole(user, allowedRoles);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: !!user,
        isLoading,
        authError,
        login,
        logout,
        refresh: fetchUser,
        roles,
        isAdmin,
        isSubAdmin,
        isMentor,
        isTrainer,
        isEducator,
        isProjectDeveloper,
        isLeader,
        isTeammate,
        isHR,
        isGuest,
        canManage,
        canManageLessons,
        canManageExams,
        canManageHomeworks,
        canManageQuestions,
        canManageHackathons,
        canManageStats,
        hasRole: checkHasRole,
        hasAnyRole: checkHasAnyRole,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
