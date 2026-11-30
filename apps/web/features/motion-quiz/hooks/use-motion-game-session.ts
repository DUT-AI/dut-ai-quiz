"use client";

import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { usePatchGameAnswer, useStartGameSession } from "@/features/game/queries";
import { createMotionGameSession, EMPTY_GAME, type MotionGameSession } from "../application/motion-game-session";
import { fetchActiveMotionGame, fetchMotionGameSession } from "../queries";

const subscribeIdle = () => () => {};
const getIdle = () => EMPTY_GAME;

export function useMotionGameSession(lessonSlug: string) {
  const client = useQueryClient();
  const create = useStartGameSession();
  const answer = usePatchGameAnswer();
  const mutationRef = useRef({ create: create.mutateAsync, answer: answer.mutateAsync });
  mutationRef.current = { create: create.mutateAsync, answer: answer.mutateAsync };
  const [instance, setInstance] = useState<MotionGameSession | null>(null);
  useEffect(() => {
    const session = createMotionGameSession({
      active: (slug) => fetchActiveMotionGame(client, slug),
      session: (id) => fetchMotionGameSession(client, id),
      start: (slug) => mutationRef.current.create({ lesson_slug: slug }),
      answer: (id, body) => mutationRef.current.answer({ session_id: id, ...body }),
    }, lessonSlug);
    setInstance(session);
    void session.load();
    return () => session.dispose();
  }, [client, lessonSlug]);
  const state = useSyncExternalStore(instance?.subscribe ?? subscribeIdle, instance?.getSnapshot ?? getIdle, getIdle);
  return { state, instance };
}
