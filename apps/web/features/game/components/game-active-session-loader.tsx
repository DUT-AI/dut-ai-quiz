"use client";

import React, { useState, useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { getErrorMessage } from "@/lib/api";
import { useActiveGameSession, useStartGameSession } from "../queries";
import type { GameSession } from "../types";
import GameContainer from "./game-container";

interface GameActiveSessionLoaderProps {
  lessonSlug: string;
}

export default function GameActiveSessionLoader({
  lessonSlug,
}: GameActiveSessionLoaderProps) {
  const router = useRouter();
  const hasCalledStartRef = useRef(false);

  const startSessionMutation = useStartGameSession();
  const { data: activeSession, isLoading } = useActiveGameSession(lessonSlug);

  const [resolvedSession, setResolvedSession] = useState<GameSession | null>(null);
  const [isLoaded, setIsLoaded] = useState(false);

  useEffect(() => {
    if (isLoaded) return;

    const startNewSession = () => {
      if (hasCalledStartRef.current) return;
      hasCalledStartRef.current = true;

      startSessionMutation.mutate(
        { lesson_slug: lessonSlug },
        {
          onSuccess: (data) => {
            setResolvedSession(data);
            setIsLoaded(true);
          },
          onError: (err: unknown) => {
            console.error("[GameActiveSessionLoader] Error starting session:", err);
            toast.error(getErrorMessage(err, "Không thể khởi tạo đấu trường!"));
            router.push(`/lessons/${lessonSlug}`);
          },
        }
      );
    };

    if (!isLoading) {
      if (activeSession) {
        setResolvedSession(activeSession);
        setIsLoaded(true);
      } else {
        startNewSession();
      }
    }
  }, [isLoading, activeSession, lessonSlug, router, isLoaded]);

  if (!isLoaded) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center bg-[#f4eedb] dark:bg-[#09090b] font-sans">
        <div className="size-12 border-4 border-indigo-500 border-t-transparent animate-spin rounded-full mb-6" />
        <p className="font-extrabold text-lg text-zinc-700 dark:text-zinc-400 font-mono animate-pulse">
          ĐANG KHỞI TẠO ĐẤU TRƯỜNG...
        </p>
      </div>
    );
  }

  return (
    <GameContainer
      key={resolvedSession?.id || "game-session"}
      lessonSlug={lessonSlug}
      initialSession={resolvedSession}
    />
  );
}
