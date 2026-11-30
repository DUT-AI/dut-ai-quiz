"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { ACTION_IDS } from "../contracts";
import { useMotionController } from "../engine/use-motion-controller";
import { ACTION_GUIDES } from "../presentation/action-guides";
import type { MotionQuestionView } from "../presentation/question-view";
import { useMotionCamera } from "./use-motion-camera";
import { useMotionGameSession } from "./use-motion-game-session";

/** Composes the camera/controller with the game application port; no client grading. */
export function useMotionQuiz(lessonSlug: string, isPlaying: boolean) {
  const { state, instance } = useMotionGameSession(lessonSlug);
  const [manualSelection, setManualSelection] = useState<{ questionId: string; id: string } | null>(null);
  const [remaining, setRemaining] = useState<number | null>(null);
  const camera = useMotionCamera();
  const baseQuestion = state.question;
  const confirm = useCallback((id: string) => { void instance?.submit(id); }, [instance]);
  const motion = useMotionController({
    engine: camera.engine,
    enabled: isPlaying && camera.phase === "running",
    canAnswer: state.phase === "ready" && state.startedAt !== null,
    sessionId: state.session?.id ?? null,
    questionId: baseQuestion?.id ?? null,
    optionIds: baseQuestion?.options?.map((option) => option.id) ?? [],
    onConfirm: confirm,
  });

  useEffect(() => { if (!isPlaying || state.phase === "complete") camera.close(); }, [isPlaying, state.phase, camera.close]);

  useEffect(() => {
    if (state.startedAt === null || !baseQuestion) { setRemaining(null); return; }
    if (!isPlaying || state.phase !== "ready") return;
    const startedAt = state.startedAt;
    const tick = () => {
      const seconds = Math.max(0, (baseQuestion.time_limit ?? 60) - (performance.now() - startedAt) / 1000);
      setRemaining(Math.ceil(seconds));
      if (seconds === 0) void instance?.submit("");
    };
    tick();
    const interval = window.setInterval(tick, 250);
    return () => window.clearInterval(interval);
  }, [baseQuestion, state.startedAt, state.phase, instance, isPlaying]);

  const question = useMemo<MotionQuestionView | null>(() => baseQuestion ? ({
    id: baseQuestion.id,
    title: baseQuestion.content,
    options: (baseQuestion.options ?? []).map((option, index) => {
      const action = motion.mapping?.optionMap[option.id] ?? ACTION_IDS[index];
      return { id: option.id, label: option.text, action, instruction: ACTION_GUIDES[action].instruction };
    }),
  }) : null, [baseQuestion, motion.mapping]);

  function startCamera(video: HTMLVideoElement) {
    if (state.phase !== "ready") return;
    setManualSelection(null);
    camera.start(video);
  }

  const activeSelection = state.selectedId ?? (camera.phase === "running" ? motion.candidateOptionId :
    manualSelection?.questionId === question?.id ? manualSelection?.id ?? null : null);
  const selectedOption = question?.options.find((option) => option.id === activeSelection) ?? null;
  const inputLocked = state.phase !== "ready" || camera.phase === "running" || camera.phase === "starting";

  return {
    state, question, camera, motion, selectedOption, remaining,
    selectedId: activeSelection, inputLocked, startCamera,
    gamification: state.result?.updated_gamification ?? state.session?.gamification,
    selectOption: (id: string) => { if (!inputLocked && question) setManualSelection({ questionId: question.id, id }); },
    submitSelection: () => { if (isPlaying && !inputLocked && activeSelection) confirm(activeSelection); },
    play: () => {
      setManualSelection(null);
      if (state.phase === "error") { void instance?.retry(true); return; }
      if (state.phase !== "result" && state.phase !== "complete") void instance?.play();
    },
    next: () => { setManualSelection(null); instance?.next(); },
    retry: () => { void instance?.retry(isPlaying); },
    restart: () => { setManualSelection(null); void instance?.restart(); },
  };
}
