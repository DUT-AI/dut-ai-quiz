"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { MotionQuizPreview } from "@/features/motion-quiz/components/motion-quiz-preview";
import { FruitSlashGame } from "@/features/fruit-slash/components/fruit-slash-game";

export function LessonGameModes({ lessonSlug, lessonName }: { lessonSlug: string; lessonName: string }) {
  const [mode, setMode] = useState<"motion" | "fruit">("motion");
  return <div className="space-y-6">
    <div className="flex flex-wrap gap-3" role="group" aria-label="Chọn chế độ game">
      <Button variant={mode === "motion" ? "default" : "outline"} aria-pressed={mode === "motion"} onClick={() => setMode("motion")}>Quiz chuyển động</Button>
      <Button variant={mode === "fruit" ? "default" : "outline"} aria-pressed={mode === "fruit"} onClick={() => setMode("fruit")}>Chém hoa quả</Button>
    </div>
    {mode === "fruit" ? <FruitSlashGame lessonSlug={lessonSlug} lessonName={lessonName} /> : <MotionQuizPreview lessonSlug={lessonSlug} lessonName={lessonName} />}
  </div>;
}
