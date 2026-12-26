"use client";

import React from "react";
import { Loader2, Check, Trash2, Save, Sparkles, BookOpen, ShieldAlert, Layers, AlertTriangle } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { Lesson } from "@/lib/types";
import { useReviewQuestionCard, type ReviewQuestion, type ReviewPoolType } from "../hooks/use-review-question-card";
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

          {/* RIGHT COLUMN: Settings, Explanation & AI Wizard */}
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
                    value={editedQuestion.lesson_id || ""}
                    onChange={(e) => handleUpdateField("lesson_id", e.target.value || null)}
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
                    value={editedQuestion.difficulty}
                    onChange={(e) => handleUpdateField("difficulty", e.target.value)}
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
                    value={editedQuestion.pool_type ?? "PRACTICE"}
                    onChange={(e) => handleUpdateField("pool_type", e.target.value as ReviewPoolType)}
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
                value={editedQuestion.solution || ""}
                onChange={(e) => handleUpdateField("solution", e.target.value)}
                rows={3}
                placeholder="Nhập lời giải hoặc sử dụng AI..."
                className="w-full rounded-2xl border border-slate-200 dark:border-white/10 bg-slate-50/50 dark:bg-zinc-800/30 px-4 py-3 text-sm outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary text-slate-800 dark:text-white transition-colors duration-200 resize-y"
              />
            </div>

            {/* AI Generator Wizard Panel */}
            <div className="relative overflow-hidden bg-gradient-to-br from-indigo-500/[0.05] via-purple-500/[0.05] to-pink-500/[0.05] dark:from-indigo-500/[0.02] dark:via-purple-500/[0.02] dark:to-pink-500/[0.02] border border-indigo-500/10 dark:border-indigo-500/20 p-5 rounded-2xl flex flex-col justify-between space-y-4">
              <div className="space-y-2">
                <label className="text-xs font-black text-indigo-600 dark:text-indigo-400 uppercase tracking-wider block flex items-center gap-1.5">
                  <Sparkles className="size-4 animate-pulse text-indigo-500" />
                  🪄 Sinh lời giải bằng Gemini AI
                </label>
                <input
                  type="text"
                  placeholder="Ví dụ: Viết chi tiết bằng Tiếng Việt..."
                  value={aiHint}
                  onChange={(e) => setAiHint(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 dark:border-white/10 bg-white dark:bg-zinc-900 px-3.5 py-2 text-xs outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 text-slate-800 dark:text-white transition-colors duration-200"
                />
                <p className="text-[10px] text-slate-400 dark:text-slate-500 leading-normal">
                  Định hướng giúp AI viết lời giải đúng theo định dạng mong muốn.
                </p>
              </div>
              <Button
                onClick={handleRegenerateSolution}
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
