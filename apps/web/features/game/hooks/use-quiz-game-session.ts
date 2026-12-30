"use client";

import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { usePatchGameAnswer, useStartGameSession } from "@/features/game/queries";
import { createQuizGameSession, EMPTY_GAME, type QuizGameSession } from "../application/quiz-game-session";
import { fetchActiveQuizGame, fetchQuizGameSession } from "../session-queries";

const subscribeIdle = () => () => {};
const getIdle = () => EMPTY_GAME;

export function useQuizGameSession(lessonSlug: string, deferClock = false) {
  const client = useQueryClient();
  const create = useStartGameSession();
  const answer = usePatchGameAnswer();
  const mutationRef = useRef({ create: create.mutateAsync, answer: answer.mutateAsync });
  mutationRef.current = { create: create.mutateAsync, answer: answer.mutateAsync };
  const [instance, setInstance] = useState<QuizGameSession | null>(null);
  useEffect(() => {
    const session = createQuizGameSession({
      active: (slug) => fetchActiveQuizGame(client, slug),
      session: (id) => fetchQuizGameSession(client, id),
      start: (slug) => mutationRef.current.create({ lesson_slug: slug }),
      answer: (id, body) => mutationRef.current.answer({ session_id: id, ...body }),
    }, lessonSlug, undefined, { deferClock });
    setInstance(session);
    void session.load();
    return () => session.dispose();
  }, [client, lessonSlug, deferClock]);
  const state = useSyncExternalStore(instance?.subscribe ?? subscribeIdle, instance?.getSnapshot ?? getIdle, getIdle);
  return { state, instance };
}
