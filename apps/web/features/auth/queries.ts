import { useQuery } from "@tanstack/react-query";
import { apiGet } from "@/lib/api";
import type { MeResponse } from "./types";

export function useMe() {
  return useQuery({
    queryKey: ["me"],
    queryFn: () => apiGet<MeResponse>("/api/v1/me"),
    staleTime: 300_000,
    retry: false,
  });
}
