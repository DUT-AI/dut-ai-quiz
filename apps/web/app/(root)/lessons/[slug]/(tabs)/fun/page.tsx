"use client";

import { MotionQuizPreview } from "@/features/motion-quiz/components/motion-quiz-preview";
import { useLessonContext } from "@/features/lessons/context/lesson-context";

export default function LessonFunPage() {
  const { lessonId, slug, lesson } = useLessonContext();
  return <MotionQuizPreview key={lessonId} lessonSlug={slug} lessonName={lesson.name} />;
}
