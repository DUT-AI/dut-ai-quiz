"use client";

import { LessonGameModes } from "@/features/game/components/lesson-game-modes";
import { useLessonContext } from "@/features/lessons/context/lesson-context";

export default function LessonFunPage() {
  const { lessonId, slug, lesson } = useLessonContext();
  return <LessonGameModes key={lessonId} lessonSlug={slug} lessonName={lesson.name} />;
}
