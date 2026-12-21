"use client";

import React from "react";
import { Loader2, Check, Trash2, Save, AlertTriangle } from "lucide-react";

import type { Lesson } from "@/lib/types";
import { Button } from "@/components/ui/button";
import {
  useReviewQuestionCard,
  type ReviewQuestion,
} from "../hooks/use-review-question-card";
import { ReviewQuestionContentEditor } from "./review/review-question-content-editor";
import { ReviewQuestionSidebar } from "./review/review-question-sidebar";

interface ReviewQuestionCardProps {
  question: ReviewQuestion;
  index: number;
  lessons: Lesson[];
  onSuccess: () => void;
}

function getDifficultyBadgeClass(diff: string) {
  switch (diff) {
    case "EASY":
      return "text-green-600 bg-green-500/10 border-green-500/20";
    case "MEDIUM":
      return "text-amber-600 bg-amber-500/10 border-amber-500/20";
    case "HARD":
      return "text-rose-600 bg-rose-500/10 border-rose-500/20";
    default:
      return "text-slate-600 bg-slate-500/10 border-slate-500/20";
  }
}

export function ReviewQuestionCard({
  question,
  index,
  lessons,
  onSuccess,
}: ReviewQuestionCardProps) {
  const {
    editedQuestion,
    submitting,
    regenerating,
    aiHint,
    setAiHint,
    handleUpdateField,
    handleUpdateOption,
    toggleOptionCorrectness,
    handleApprove,
    handleSaveDraft,
    handleReject,
    handleRegenerateSolution,
  } = useReviewQuestionCard(question, onSuccess);

  if (!editedQuestion) return null;

  const lessonName =
    lessons.find((l) => l.id === editedQuestion.lesson_id)?.name ||
    "Chưa gắn bài học";

  const difficultyLabel =
    editedQuestion.difficulty === "EASY"
      ? "Dễ"
      : editedQuestion.difficulty === "MEDIUM"
      ? "Trung bình"
      : "Khó";

  return (
    <div className="bg-white dark:bg-zinc-900 border border-slate-200/60 dark:border-white/5 rounded-3xl shadow-md overflow-hidden transition-colors duration-300">
      {/* Top Banner Accent */}
      <div className="h-1 bg-gradient-to-r from-primary/50 via-violet-500/50 to-primary/50" />

      <div className="p-6 md:p-8 space-y-6">
        {/* Card Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-100 dark:border-white/5 pb-4">
          <div className="flex flex-wrap items-center gap-3">
            <span className="text-sm font-black text-primary uppercase tracking-wider bg-primary/5 px-3 py-1 rounded-xl">
              CÂU HỎI NHÁP #{index}
            </span>
            <span className="text-[11px] font-bold text-amber-600 bg-amber-500/10 border border-amber-500/20 px-2.5 py-1 rounded-xl uppercase tracking-wider">
              DRAFT
            </span>
            <span className="text-[11px] font-bold text-slate-500 dark:text-slate-400 bg-slate-50 dark:bg-zinc-800 px-2.5 py-1 rounded-xl border border-slate-200/50 dark:border-white/5">
              Bài học: {lessonName}
            </span>
            {editedQuestion.duplicate_status === "POSSIBLE_DUPLICATE" && (
              <span className="text-[11px] font-bold text-rose-600 dark:text-rose-400 bg-rose-500/10 border border-rose-500/20 px-2.5 py-1 rounded-xl uppercase tracking-wider flex items-center gap-1 animate-pulse">
                <AlertTriangle className="size-3" /> Nguy cơ trùng lặp
              </span>
            )}
          </div>

          <div className="flex items-center gap-2">
            <span
              className={`text-[11px] font-bold border px-2.5 py-1 rounded-xl uppercase tracking-wider ${getDifficultyBadgeClass(
                editedQuestion.difficulty ?? "EASY"
              )}`}
            >
              Độ khó: {difficultyLabel}
            </span>
          </div>
        </div>

        {/* Two-Column Responsive Layout */}
        <div className="flex flex-col lg:flex-row gap-8">
          <ReviewQuestionContentEditor
            question={editedQuestion}
            onContentChange={(val) => handleUpdateField("content", val)}
            onOptionTextChange={(oIdx, text) =>
              handleUpdateOption(oIdx, "text", text)
            }
            onToggleCorrectness={toggleOptionCorrectness}
          />

          <ReviewQuestionSidebar
            question={editedQuestion}
            lessons={lessons}
            aiHint={aiHint}
            regenerating={regenerating}
            onAiHintChange={setAiHint}
            onLessonChange={(lessonId) => handleUpdateField("lesson_id", lessonId)}
            onDifficultyChange={(diff) => handleUpdateField("difficulty", diff)}
            onPoolTypeChange={(poolType) =>
              handleUpdateField("pool_type", poolType)
            }
            onSolutionChange={(solution) =>
              handleUpdateField("solution", solution)
            }
            onRegenerateSolution={handleRegenerateSolution}
          />
        </div>

        {/* Actions Footer */}
        <div className="flex flex-col sm:flex-row items-center justify-between gap-4 pt-6 border-t border-slate-100 dark:border-white/5">
          <Button
            onClick={handleReject}
            disabled={submitting}
            variant="ghost"
            className="w-full sm:w-auto rounded-xl px-5 h-11 text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-500/10 text-xs font-black transition-colors"
          >
            <Trash2 className="size-4 mr-2 inline" /> Hủy & Xóa bỏ
          </Button>

          <div className="flex flex-col sm:flex-row items-center gap-3 w-full sm:w-auto">
            <Button
              onClick={handleSaveDraft}
              disabled={submitting}
              variant="outline"
              className="w-full sm:w-auto rounded-xl px-5 h-11 border-slate-200 dark:border-white/10 text-slate-700 dark:text-slate-300 text-xs font-black hover:bg-slate-50 dark:hover:bg-white/5 transition-colors duration-200"
            >
              {submitting ? (
                <Loader2 className="size-4 animate-spin mr-2 inline" />
              ) : (
                <Save className="size-4 mr-2 inline" />
              )}
              Lưu nháp
            </Button>
            <Button
              onClick={handleApprove}
              disabled={submitting}
              className="w-full sm:w-auto rounded-xl px-6 h-11 !bg-emerald-600 hover:!bg-emerald-700 !text-white dark:!bg-emerald-700 dark:hover:!bg-emerald-600 dark:!text-emerald-50 shadow-md text-xs font-black flex items-center justify-center gap-2 transition-colors duration-200 hover:scale-[1.01]"
            >
              {submitting ? (
                <Loader2 className="size-4 animate-spin shrink-0" />
              ) : (
                <Check className="size-4 shrink-0" />
              )}
              Duyệt công khai
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
