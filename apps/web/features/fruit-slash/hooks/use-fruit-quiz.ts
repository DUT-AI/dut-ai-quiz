"use client";

import { useCallback, useEffect, useState } from "react";
import { useQuizGameSession } from "@/features/game/hooks/use-quiz-game-session";

/** Live mode always uses the authenticated game API, without a demo fallback. */
export function useFruitQuiz(lessonSlug: string) {
  return useFruitSession(useQuizGameSession(lessonSlug, true));
}

/** Common timing/presentation orchestration for an explicitly chosen data source. */
export function useFruitSession({ state, instance }: ReturnType<typeof useQuizGameSession>) {
  const [playing, setPlaying] = useState(false);
  const [remaining, setRemaining] = useState<number | null>(null);

  const play = useCallback(async () => {
    if (!instance || document.hidden) return;
    setPlaying(true);
    const phase = instance.getSnapshot().phase;
    if (phase === "error") await instance.retry(true);
    else if (phase !== "result" && phase !== "complete") await instance.play();
  }, [instance]);

  const exit = useCallback(() => setPlaying(false), []);
  const beginQuestion = useCallback(() => { if (playing) instance?.beginQuestion(); }, [instance, playing]);
  const submit = useCallback((optionId: string) => {
    if (!playing || !instance) return;
    const current = instance.getSnapshot();
    if (current.phase !== "ready" || current.startedAt === null || !current.question) return;
    // Resolve clicks/swipes racing the last countdown tick as timeout, not a late answer.
    const expired = performance.now() - current.startedAt >= current.question.time_limit * 1000;
    void instance.submit(expired ? "" : optionId);
  }, [instance, playing]);

  useEffect(() => {
    if (!playing || state.phase !== "ready" || state.startedAt === null || !state.question) return;
    const startedAt = state.startedAt;
    const timeLimit = state.question.time_limit;
    const tick = () => {
      const seconds = Math.max(0, timeLimit - (performance.now() - startedAt) / 1000);
      setRemaining(Math.ceil(seconds));
      if (seconds <= 0) void instance?.submit("");
    };
    tick();
    const interval = window.setInterval(tick, 100);
    return () => window.clearInterval(interval);
  }, [playing, state.phase, state.startedAt, state.question, instance]);

  useEffect(() => {
    if (!playing || state.phase !== "result") return;
    const timer = window.setTimeout(() => instance?.next(), 1500);
    return () => window.clearTimeout(timer);
  }, [playing, state.phase, state.result, instance]);

  useEffect(() => {
    const onVisibility = () => { if (document.hidden) exit(); };
    document.addEventListener("visibilitychange", onVisibility);
    return () => document.removeEventListener("visibilitychange", onVisibility);
  }, [exit]);

  return {
    state, playing, available: Boolean(instance), remaining: state.startedAt === null ? state.question?.time_limit ?? null : remaining,
    play, exit, beginQuestion, submit,
    retry: () => { void instance?.retry(playing); },
    restart: () => { setPlaying(true); void instance?.restart(); },
    gamification: state.result?.updated_gamification ?? state.session?.gamification,
  };
}
