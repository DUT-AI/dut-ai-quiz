"use client";

import { useCallback, useEffect, useState, useSyncExternalStore } from "react";
import { createQuizTestSession } from "../application/quiz-test-session";
import type { Expression } from "../config/recognition";
import { QUIZ_QUESTIONS } from "../playground/quiz-questions";

export function useQuizTest() {
  const [session] = useState(() => createQuizTestSession(QUIZ_QUESTIONS));
  const state = useSyncExternalStore(session.subscribe, session.getSnapshot, session.getSnapshot);
  const confirm = useCallback((expression: Expression, capturedAt: number) => {
    const current = session.getSnapshot();
    session.answerExpression(current.turnKey, expression, capturedAt);
  }, [session]);
  useEffect(() => {
    const timer = setInterval(session.tick, 100);
    return () => clearInterval(timer);
  }, [session]);
  useEffect(() => {
    if (state.phase !== "feedback" || state.paused) return;
    const timer = setTimeout(() => session.next(state.turnKey), 2000);
    return () => clearTimeout(timer);
  }, [session, state.phase, state.paused, state.turnKey]);
  return { state, session, confirm, question: QUIZ_QUESTIONS[state.questionIndex], questions: QUIZ_QUESTIONS };
}
