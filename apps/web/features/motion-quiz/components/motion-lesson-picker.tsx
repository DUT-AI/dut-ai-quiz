"use client";

import { useState } from "react";
import { useLessons } from "@/features/lessons/queries";
import { Button } from "@/components/ui/button";
import { gameErrorMessage } from "../application/motion-game-session";
import { MotionQuizPreview } from "./motion-quiz-preview";

export function MotionLessonPicker() {
  const { data, isPending, error, refetch } = useLessons();
  const [slug, setSlug] = useState("");
  const lessons = data?.filter((lesson) => lesson.slug && lesson.has_game_questions !== false) ?? [];
  const selected = lessons.find((lesson) => lesson.slug === slug) ?? lessons[0];
  if (isPending) return <p role="status" className="text-muted-foreground">Đang tải danh sách bài học…</p>;
  if (error) return <div role="alert" className="space-y-3"><p>{gameErrorMessage(error)}</p><Button onClick={() => { void refetch(); }}>Thử tải lại bài học</Button></div>;
  if (!selected?.slug) return <p className="text-muted-foreground">Chưa có bài học có câu hỏi game. Hãy thêm câu hỏi vào nhóm GAME của bài học để bắt đầu.</p>;
  return <div className="space-y-6">
    <label className="flex flex-wrap items-center gap-3 text-sm font-semibold">
      Bài học
      <select value={selected.slug} onChange={(event) => setSlug(event.target.value)} className="max-w-full rounded-xl border border-border bg-background px-4 py-3 text-foreground">
        {lessons.map((lesson) => <option key={lesson.id} value={lesson.slug!}>{lesson.name}</option>)}
      </select>
    </label>
    <MotionQuizPreview key={selected.slug} lessonSlug={selected.slug} lessonName={selected.name} />
  </div>;
}
