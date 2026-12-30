"use client";

import { useEffect, useState, useSyncExternalStore } from "react";
import { createQuizGameSession, EMPTY_GAME, type QuizGameSession } from "@/features/game/application/quiz-game-session";
import { createDemoGateway, DEMO_LESSON_SLUG } from "../demo/demo-gateway";
import { useFruitSession } from "./use-fruit-quiz";

const subscribeIdle = () => () => {};
const getIdle = () => EMPTY_GAME;

export function useFruitDemo() {
  const [instance, setInstance] = useState<QuizGameSession | null>(null);
  useEffect(() => {
    const session = createQuizGameSession(createDemoGateway(), DEMO_LESSON_SLUG, undefined, { deferClock: true });
    setInstance(session);
    void session.load();
    return () => session.dispose();
  }, []);
  const state = useSyncExternalStore(instance?.subscribe ?? subscribeIdle, instance?.getSnapshot ?? getIdle, getIdle);
  return useFruitSession({ state, instance });
}
