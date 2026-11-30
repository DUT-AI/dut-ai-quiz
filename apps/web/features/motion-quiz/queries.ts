import type { QueryClient } from "@tanstack/react-query";
import { apiGet } from "@/lib/api";
import type { GameSession } from "@/features/game/types";

export function fetchActiveMotionGame(client: QueryClient, slug: string) {
  return client.fetchQuery({
    queryKey: ["game", "sessions", "active", slug], staleTime: 0, retry: false,
    queryFn: async () => {
      try { return await apiGet<GameSession>(`/api/v1/game/sessions/active?lesson_slug=${encodeURIComponent(slug)}`); }
      catch (error) {
        if (typeof error === "object" && error !== null && "status" in error && error.status === 404) return null;
        throw error;
      }
    },
  });
}

export function fetchMotionGameSession(client: QueryClient, id: string) {
  return client.fetchQuery({
    queryKey: ["game", "sessions", id], staleTime: 0, retry: false,
    queryFn: () => apiGet<GameSession>(`/api/v1/game/sessions/${encodeURIComponent(id)}`),
  });
}
