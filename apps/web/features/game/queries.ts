import {
  useQuery,
  useMutation,
  useQueryClient,
  type UseQueryOptions,
} from "@tanstack/react-query";
import { apiGet, apiPost, apiPatch } from "@/lib/api";
import type {
  GameSession,
  GamificationAnswerResult,
  GamificationUseItemResult,
  GameLeaderboardRow,
  GameLessonSummary,
  UserMatchHistoryResponse,
  GameSessionReview,
} from "./types";

type ExtraQueryOptions<TData, TError = Error> = Omit<
  UseQueryOptions<TData, TError, TData>,
  "queryKey" | "queryFn"
>;

export function useActiveGameSession(
  lessonSlug: string,
  options?: ExtraQueryOptions<GameSession, Error & { status?: number }>
) {
  return useQuery<GameSession, Error & { status?: number }>({
    queryKey: ["game", "sessions", "active", lessonSlug],
    queryFn: () =>
      apiGet<GameSession>(
        `/api/v1/game/sessions/active?lesson_slug=${encodeURIComponent(lessonSlug)}`
      ),
    staleTime: 0,
    gcTime: 0, // Disable caching so it's always fetched fresh when component mounts
    retry: false, // Don't retry on 404
    enabled: !!lessonSlug,
    refetchOnWindowFocus: false,
    ...options,
  });
}

export function useStartGameSession() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: { lesson_slug: string }) =>
      apiPost<GameSession>("/api/v1/game/sessions", body),
    onSuccess: (data, variables) => {
      qc.setQueryData(
        ["game", "sessions", "active", variables.lesson_slug],
        data
      );
      void qc.invalidateQueries({
        queryKey: ["game", "sessions", "active", variables.lesson_slug],
      });
    },
  });
}

export function useGetGameSession(
  sessionId: string,
  options?: ExtraQueryOptions<GameSession>
) {
  return useQuery<GameSession>({
    queryKey: ["game", "sessions", sessionId],
    queryFn: () => apiGet<GameSession>(`/api/v1/game/sessions/${sessionId}`),
    enabled: !!sessionId,
    ...options,
  });
}

export function useGameSessionReview(
  sessionId: string,
  options?: ExtraQueryOptions<GameSessionReview>
) {
  return useQuery<GameSessionReview>({
    queryKey: ["game", "sessions", sessionId, "review"],
    queryFn: () =>
      apiGet<GameSessionReview>(`/api/v1/game/sessions/${sessionId}/review`),
    enabled: !!sessionId,
    staleTime: 60_000,
    ...options,
  });
}

export function usePatchGameAnswer() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: {
      session_id: string;
      question_id: string;
      option_id: string;
      time_response: number;
      activate_shield?: boolean;
      activate_double_points?: boolean;
    }) => {
      const { session_id, ...payload } = body;
      return apiPatch<GamificationAnswerResult>(
        `/api/v1/game/sessions/${session_id}/answers`,
        payload
      );
    },
    onSuccess: (data) => {
      if (data.is_game_over) {
        void qc.invalidateQueries({ queryKey: ["game", "sessions"] });
        void qc.invalidateQueries({ queryKey: ["game", "leaderboard"] });
        void qc.invalidateQueries({ queryKey: ["game", "history", "summary"] });
      }
    },
  });
}

export function useUseGameItem() {
  return useMutation({
    mutationFn: (body: {
      session_id: string;
      item_name: string;
      question_id: string;
    }) => {
      const { session_id, ...payload } = body;
      return apiPost<GamificationUseItemResult>(
        `/api/v1/game/sessions/${session_id}/use-item`,
        payload
      );
    },
  });
}

export function useFinishGameSession() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (sessionId: string) =>
      apiPost<GameSession>(`/api/v1/game/sessions/${sessionId}/finish`, {}),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["game", "sessions"] });
      void qc.invalidateQueries({ queryKey: ["game", "leaderboard"] });
      void qc.invalidateQueries({ queryKey: ["game", "history", "summary"] });
    },
  });
}

export function useGameLeaderboard(
  lessonSlug: string,
  options?: ExtraQueryOptions<GameLeaderboardRow[]>
) {
  return useQuery<GameLeaderboardRow[]>({
    queryKey: ["game", "leaderboard", lessonSlug],
    queryFn: () =>
      apiGet<GameLeaderboardRow[]>(
        `/api/v1/game/${encodeURIComponent(lessonSlug)}/leaderboard`
      ),
    enabled: !!lessonSlug,
    staleTime: 10_000,
    ...options,
  });
}

export function useGameHistorySummary(
  options?: ExtraQueryOptions<GameLessonSummary[]>
) {
  return useQuery<GameLessonSummary[]>({
    queryKey: ["game", "history", "summary"],
    queryFn: () => apiGet<GameLessonSummary[]>("/api/v1/game/history/summary"),
    staleTime: 5000,
    ...options,
  });
}

export function useUserMatchHistory(
  lessonSlug: string,
  userId: number | null,
  options?: ExtraQueryOptions<UserMatchHistoryResponse>
) {
  return useQuery<UserMatchHistoryResponse>({
    queryKey: ["game", "history", lessonSlug, userId],
    queryFn: () =>
      apiGet<UserMatchHistoryResponse>(
        `/api/v1/game/${encodeURIComponent(lessonSlug)}/history/${userId!}`
      ),
    enabled: !!lessonSlug && !!userId,
    staleTime: 10_000,
    ...options,
  });
}
