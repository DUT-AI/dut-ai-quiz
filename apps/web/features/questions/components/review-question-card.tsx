"use client";

import React from "react";
import { Loader2, Check, Trash2, Save, AlertTriangle } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { Lesson } from "@/lib/types";
import { useReviewQuestionCard, type ReviewQuestion } from "../hooks/use-review-question-card";
import { ReviewQuestionSidebar } from "./review/review-question-sidebar";
import { ReviewQuestionContentEditor } from "./review/review-question-content-editor";

interface ReviewQuestionCardProps {
  question: ReviewQuestion;
  edits: Partial<ReviewQuestion>;
  onEdit: (changes: Partial<ReviewQuestion>) => void;
  selected: boolean;
  onSelect: () => void;
  error?: string;
  index: number;
  lessons: Lesson[];
  onSuccess: (stillDraft: boolean) => void;
}

export function ReviewQuestionCard({
  question,
  edits,
  onEdit,
  selected,
  onSelect,
  error,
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
  } = useReviewQuestionCard({ ...question, ...edits }, edits, onEdit, onSuccess);

  const getDifficultyColor = (diff: string) => {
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
  };

  return (
    <div className={`scroll-mt-36 bg-white dark:bg-zinc-900 border rounded-3xl shadow-md overflow-hidden transition-colors ${selected ? "border-primary ring-1 ring-primary/30" : "border-slate-200/60 dark:border-white/5"}`}>
      {/* Top Banner Accent */}
      <div className="h-1 bg-gradient-to-r from-primary/50 via-violet-500/50 to-primary/50" />

      <div className="p-6 md:p-8 space-y-6">
        {/* Card Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-100 dark:border-white/5 pb-4">
          <div className="flex flex-wrap items-center gap-3">
            <label className="flex cursor-pointer items-center gap-2 text-sm font-black text-primary uppercase tracking-wider bg-primary/5 px-3 py-1 rounded-xl">
              <input
                type="checkbox"
                aria-label={`Chọn câu hỏi ${index}`}
                checked={selected}
                disabled={submitting || regenerating}
                onChange={onSelect}
                className="size-5 cursor-pointer accent-primary"
              />
              CÂU HỎI NHÁP #{index}
            </label>
            <span className="text-[11px] font-bold text-amber-600 bg-amber-500/10 border border-amber-500/20 px-2.5 py-1 rounded-xl uppercase tracking-wider">
              DRAFT
            </span>
            <span className="text-[11px] font-bold text-slate-500 dark:text-slate-400 bg-slate-50 dark:bg-zinc-800 px-2.5 py-1 rounded-xl border border-slate-200/50 dark:border-white/5">
              Bài học: {lessons.find((l) => l.id === editedQuestion.lesson_id)?.name || "Chưa gắn bài học"}
            </span>
            {editedQuestion.duplicate_status === "POSSIBLE_DUPLICATE" && (
              <span className="text-[11px] font-bold text-rose-600 dark:text-rose-400 bg-rose-500/10 border border-rose-500/20 px-2.5 py-1 rounded-xl uppercase tracking-wider flex items-center gap-1 animate-pulse">
                <AlertTriangle className="size-3" /> Nguy cơ trùng lặp
              </span>
            )}
          </div>

          <div className="flex items-center gap-2">
            <span className={`text-[11px] font-bold border px-2.5 py-1 rounded-xl uppercase tracking-wider ${getDifficultyColor(editedQuestion.difficulty ?? "EASY")}`}>
              Độ khó: {editedQuestion.difficulty === "EASY" ? "Dễ" : editedQuestion.difficulty === "MEDIUM" ? "Trung bình" : "Khó"}
            </span>
          </div>
        </div>

        {error && <p role="alert" className="text-sm font-semibold text-rose-600 dark:text-rose-400">{error}</p>}
        {/* Two-Column Responsive Layout */}
        <div className="flex flex-col lg:flex-row gap-8">

          <ReviewQuestionContentEditor
            question={editedQuestion}
            onContentChange={value => handleUpdateField("content", value)}
            onOptionTextChange={handleUpdateOption}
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
            disabled={submitting || regenerating}
            variant="ghost"
            className="w-full sm:w-auto rounded-xl px-5 h-11 text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-500/10 text-xs font-black transition-colors"
          >
            <Trash2 className="size-4 mr-2 inline" /> Hủy & Xóa bỏ
          </Button>

          <div className="flex flex-col sm:flex-row items-center gap-3 w-full sm:w-auto">
            <Button
              onClick={handleSaveDraft}
              disabled={submitting || regenerating}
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
              disabled={submitting || regenerating}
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
