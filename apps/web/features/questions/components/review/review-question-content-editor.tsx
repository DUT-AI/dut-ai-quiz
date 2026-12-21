"use client";

import React, { useState } from "react";
import { Check } from "lucide-react";

import type { QuestionOptionOut } from "@/lib/types";
import { LiveDuplicateChecker } from "@/components/pdf-import/live-duplicate-checker";
import { Markdown } from "@/components/markdown";
import type { ReviewQuestion } from "../../hooks/use-review-question-card";

interface ReviewQuestionContentEditorProps {
  question: ReviewQuestion;
  onContentChange: (content: string) => void;
  onOptionTextChange: (index: number, text: string) => void;
  onToggleCorrectness: (index: number) => void;
}

export function ReviewQuestionContentEditor({
  question,
  onContentChange,
  onOptionTextChange,
  onToggleCorrectness,
}: ReviewQuestionContentEditorProps) {
  const [isEditingContent, setIsEditingContent] = useState(false);
  const [isExpanded, setIsExpanded] = useState(false);

  return (
    <div className="flex-1 space-y-6">
      {/* Content text */}
      <div className="space-y-2">
        <label className="text-xs font-black text-slate-500 dark:text-slate-400 uppercase tracking-wider block">
          Nội dung câu hỏi
        </label>
        {isEditingContent ? (
          <textarea
            value={question.content}
            onChange={(e) => onContentChange(e.target.value)}
            onBlur={() => setIsEditingContent(false)}
            autoFocus
            rows={5}
            className="w-full rounded-2xl border border-slate-200 dark:border-white/10 bg-slate-50/50 dark:bg-zinc-800/30 px-4 py-3 text-sm outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary text-slate-800 dark:text-white transition-colors duration-200 resize-y"
          />
        ) : (
          <div
            onClick={() => setIsEditingContent(true)}
            className="group/question relative cursor-text border border-slate-200 dark:border-white/10 bg-slate-50/50 dark:bg-zinc-800/30 hover:bg-slate-100/50 dark:hover:bg-zinc-800/50 rounded-2xl p-4 transition-colors duration-200"
          >
            <div className={`relative ${!isExpanded ? "max-h-24 overflow-hidden" : ""}`}>
              <Markdown
                content={question.content}
                className="text-sm prose prose-slate dark:prose-invert max-w-none"
              />

              {!isExpanded && (
                <div className="absolute bottom-0 left-0 right-0 h-10 bg-gradient-to-t from-slate-50/90 dark:from-zinc-950/40 to-transparent pointer-events-none" />
              )}
            </div>

            <div className="flex items-center justify-between mt-2 pt-2 border-t border-slate-200/40 dark:border-white/5 select-none">
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  setIsExpanded(!isExpanded);
                }}
                className="text-xs font-bold text-primary hover:underline flex items-center gap-1"
              >
                {isExpanded ? "Thu gọn" : "Xem thêm"}
              </button>
              <span className="text-[10px] text-slate-400 opacity-0 group-hover/question:opacity-100 transition-opacity">
                Click để chỉnh sửa
              </span>
            </div>
          </div>
        )}
        <LiveDuplicateChecker
          content={question.content}
          poolType={question.pool_type ?? undefined}
        />
      </div>

      {/* Options Choices */}
      <div className="space-y-3">
        <label className="text-xs font-black text-slate-500 dark:text-slate-400 uppercase tracking-wider block">
          Các phương án trả lời
        </label>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {question.options?.map((opt: QuestionOptionOut, oIdx: number) => {
            const label = String.fromCharCode(65 + oIdx);
            return (
              <div
                key={opt.id || oIdx}
                className={`flex items-center gap-3 border rounded-2xl p-3.5 transition-colors duration-200 focus-within:ring-2 ${
                  opt.is_correct
                    ? "border-emerald-500/40 bg-emerald-500/[0.03] dark:bg-emerald-500/[0.05] focus-within:ring-emerald-500/20"
                    : "border-slate-200 dark:border-white/5 bg-slate-50/50 dark:bg-zinc-800/30 focus-within:ring-primary/20 focus-within:border-primary"
                }`}
              >
                <button
                  type="button"
                  onClick={() => onToggleCorrectness(oIdx)}
                  className={`size-6 rounded-lg border flex items-center justify-center shrink-0 transition-colors ${
                    opt.is_correct
                      ? "bg-emerald-500 border-emerald-500 text-white shadow-sm"
                      : "border-slate-300 dark:border-zinc-700 hover:border-emerald-500 text-transparent"
                  }`}
                >
                  <Check className="size-4" />
                </button>

                <span
                  className={`size-6 rounded-lg text-xs font-black flex items-center justify-center shrink-0 transition-colors ${
                    opt.is_correct
                      ? "bg-emerald-500/20 text-emerald-600 dark:text-emerald-400"
                      : "bg-slate-100 text-slate-500 dark:bg-zinc-800 dark:text-slate-400"
                  }`}
                >
                  {label}
                </span>

                <input
                  type="text"
                  value={opt.text}
                  onChange={(e) => onOptionTextChange(oIdx, e.target.value)}
                  className="flex-1 bg-transparent text-sm border-0 outline-none text-slate-800 dark:text-white font-medium"
                />
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
