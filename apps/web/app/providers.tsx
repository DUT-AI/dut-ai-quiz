"use client";

import {
  QueryClient,
  QueryClientProvider,
  QueryCache,
  MutationCache,
} from "@tanstack/react-query";
import { useState } from "react";
import { toast } from "sonner";
import { AuthProvider } from "@/context/auth-context";
import { getErrorMessage, getErrorStatus } from "@/lib/api";

export function Providers({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        queryCache: new QueryCache({
          onError: (error: unknown, query) => {
            const status = getErrorStatus(error);
            if (status === 401) return;
            if (query.queryKey[0] === "questions" && query.queryKey[1] === "related-live") return;
            if (
              status === 404 &&
              query.queryKey?.[0] === "game" &&
              query.queryKey?.[1] === "sessions" &&
              query.queryKey?.[2] === "active"
            ) {
              return;
            }
            const message = getErrorMessage(
              error,
              "Đã có lỗi xảy ra ở hệ thống vui lòng liên hệ admin!"
            );
            toast.error(message);
          },
        }),
        mutationCache: new MutationCache({
          onError: (error: unknown) => {
            if (getErrorStatus(error) === 401) return;
            const message = getErrorMessage(error, "Yêu cầu thực hiện thất bại");
            if (
              message.includes("PDF_LOCKED") ||
              message.includes("INVALID_PASSWORD") ||
              message.includes("Mật khẩu PDF không đúng")
            ) {
              return;
            }
            toast.error(message);
          },
        }),
        defaultOptions: {
          queries: {
            staleTime: 30_000,
            retry: 1,
          },
        },
      })
  );

  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>{children}</AuthProvider>
    </QueryClientProvider>
  );
}
