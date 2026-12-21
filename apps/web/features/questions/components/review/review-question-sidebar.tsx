"use client";

import React from "react";
import { Loader2, Sparkles, BookOpen, ShieldAlert, Layers } from "lucide-react";

import type { Lesson } from "@/lib/types";
import { Button } from "@/components/ui/button";
import type {
  ReviewPoolType,
  ReviewQuestion,
} from "../../hooks/use-review-question-card";

interface ReviewQuestionSidebarProps {
  question: ReviewQuestion;
  lessons: Lesson[];
  aiHint: string;
  regenerating: boolean;
  onAiHintChange: (value: string) => void;
  onLessonChange: (lessonId: string | null) => void;
  onDifficultyChange: (difficulty: string) => void;
  onPoolTypeChange: (poolType: ReviewPoolType) => void;
  onSolutionChange: (solution: string) => void;
  onRegenerateSolution: () => void;
}

export function ReviewQuestionSidebar({
  question,
  lessons,
  aiHint,
  regenerating,
  onAiHintChange,
  onLessonChange,
  onDifficultyChange,
  onPoolTypeChange,
  onSolutionChange,
  onRegenerateSolution,
}: ReviewQuestionSidebarProps) {
  return (
    <div className="w-full lg:w-[400px] shrink-0 space-y-6">
      {/* Quick Settings Panel */}
      <div className="bg-slate-50/50 dark:bg-zinc-800/20 border border-slate-200/50 dark:border-white/5 p-5 rounded-2xl space-y-4">
        <h4 className="text-xs font-black text-slate-500 dark:text-slate-400 uppercase tracking-wider border-b border-slate-100 dark:border-white/5 pb-2">
          Thiết lập câu hỏi
        </h4>

        <div className="grid grid-cols-1 gap-3.5">
          {/* Lesson */}
          <div className="space-y-1">
            <label className="text-[10px] font-bold text-slate-400 dark:text-slate-500 uppercase tracking-wider flex items-center gap-1">
              <BookOpen className="size-3" /> Bài học liên quan
            </label>
            <select
              value={question.lesson_id || ""}
              onChange={(e) => onLessonChange(e.target.value || null)}
              className="w-full rounded-xl border border-slate-200 dark:border-white/10 bg-white dark:bg-zinc-800 px-3 py-2 text-xs font-bold outline-none text-slate-700 dark:text-slate-300 focus:ring-2 focus:ring-primary/20 focus:border-primary cursor-pointer transition-colors duration-200"
            >
              <option value="">Chưa gắn bài học</option>
              {lessons.map((l) => (
                <option key={l.id} value={l.id}>
                  {l.name}
                </option>
              ))}
            </select>
          </div>

          {/* Difficulty */}
          <div className="space-y-1">
            <label className="text-[10px] font-bold text-slate-400 dark:text-slate-500 uppercase tracking-wider flex items-center gap-1">
              <ShieldAlert className="size-3" /> Độ khó
            </label>
            <select
              value={question.difficulty}
              onChange={(e) => onDifficultyChange(e.target.value)}
              className="w-full rounded-xl border border-slate-200 dark:border-white/10 bg-white dark:bg-zinc-800 px-3 py-2 text-xs font-bold outline-none text-slate-700 dark:text-slate-300 focus:ring-2 focus:ring-primary/20 focus:border-primary cursor-pointer transition-colors duration-200"
            >
              <option value="EASY">Dễ</option>
              <option value="MEDIUM">Trung bình</option>
              <option value="HARD">Khó</option>
            </select>
          </div>

          {/* Pool Type */}
          <div className="space-y-1">
            <label className="text-[10px] font-bold text-slate-400 dark:text-slate-500 uppercase tracking-wider flex items-center gap-1">
              <Layers className="size-3" /> Dạng câu hỏi
            </label>
            <select
              value={question.pool_type ?? "PRACTICE"}
              onChange={(e) => onPoolTypeChange(e.target.value as ReviewPoolType)}
              className="w-full rounded-xl border border-slate-200 dark:border-white/10 bg-white dark:bg-zinc-800 px-3 py-2 text-xs font-bold outline-none text-slate-700 dark:text-slate-300 focus:ring-2 focus:ring-primary/20 focus:border-primary cursor-pointer transition-colors duration-200"
            >
              <option value="PRACTICE">Luyện tập</option>
              <option value="EXAM">Thi cử/Kiểm tra</option>
              <option value="GAME">Giải đấu</option>
            </select>
          </div>
        </div>
      </div>

      {/* Solution Input */}
      <div className="space-y-2">
        <label className="text-xs font-black text-slate-500 dark:text-slate-400 uppercase tracking-wider block">
          Lời giải chi tiết
        </label>
        <textarea
          value={question.solution || ""}
          onChange={(e) => onSolutionChange(e.target.value)}
          rows={3}
          placeholder="Nhập lời giải hoặc sử dụng AI..."
          className="w-full rounded-2xl border border-slate-200 dark:border-white/10 bg-slate-50/50 dark:bg-zinc-800/30 px-4 py-3 text-sm outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary text-slate-800 dark:text-white transition-colors duration-200 resize-y"
        />
      </div>

      {/* AI Generator Wizard Panel */}
      <div className="relative overflow-hidden bg-gradient-to-br from-indigo-500/[0.05] via-purple-500/[0.05] to-pink-500/[0.05] dark:from-indigo-500/[0.02] dark:via-purple-500/[0.02] dark:to-pink-500/[0.02] border border-indigo-500/10 dark:border-indigo-500/20 p-5 rounded-2xl flex flex-col justify-between space-y-4">
        <div className="space-y-2">
          <label className="text-xs font-black text-indigo-600 dark:text-indigo-400 uppercase tracking-wider flex items-center gap-1.5">
            <Sparkles className="size-4 animate-pulse text-indigo-500" />
            🪄 Sinh lời giải bằng Gemini AI
          </label>
          <input
            type="text"
            placeholder="Ví dụ: Viết chi tiết bằng Tiếng Việt..."
            value={aiHint}
            onChange={(e) => onAiHintChange(e.target.value)}
            className="w-full rounded-xl border border-slate-200 dark:border-white/10 bg-white dark:bg-zinc-900 px-3.5 py-2 text-xs outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 text-slate-800 dark:text-white transition-colors duration-200"
          />
          <p className="text-[10px] text-slate-400 dark:text-slate-500 leading-normal">
            Định hướng giúp AI viết lời giải đúng theo định dạng mong muốn.
          </p>
        </div>
        <Button
          onClick={onRegenerateSolution}
          disabled={regenerating}
          variant="outline"
          className="w-full border-indigo-500/30 text-indigo-600 dark:text-indigo-400 hover:bg-indigo-500/10 dark:hover:bg-indigo-500/20 rounded-xl text-xs font-black h-10 flex items-center justify-center gap-1.5 transition-colors duration-200 shadow-sm"
        >
          {regenerating ? (
            <>
              <Loader2 className="size-3.5 animate-spin" />
              AI đang viết...
            </>
          ) : (
            <>
              <Sparkles className="size-3.5 text-indigo-500" />
              Sinh lời giải tự động
            </>
          )}
        </Button>
      </div>
    </div>
  );
}
