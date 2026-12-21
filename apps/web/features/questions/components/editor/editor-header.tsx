"use client";

import React from "react";
import { Controller, type Control } from "react-hook-form";
import { Columns, Edit3, Eye, X } from "lucide-react";
import type { QuestionFormValues } from "@/features/questions/types";
import { LessonSelector } from "../lesson-selector";

export type QuestionEditorViewMode = "split" | "editor" | "preview";

interface EditorHeaderProps {
  isEdit: boolean;
  control: Control<QuestionFormValues>;
  viewMode: QuestionEditorViewMode;
  onChangeViewMode: (mode: QuestionEditorViewMode) => void;
  onClose: () => void;
}

export function EditorHeader({
  isEdit,
  control,
  viewMode,
  onChangeViewMode,
  onClose,
}: EditorHeaderProps) {
  return (
    <div className="px-6 md:px-8 py-3.5 border-b border-gray-100 dark:border-white/10 flex flex-wrap items-center justify-between gap-4 shrink-0 bg-white dark:bg-navy-blue z-20">
      <div className="flex items-center gap-3 md:gap-4 min-w-0">
        <div className="size-10 rounded-2xl bg-primary/10 flex items-center justify-center text-primary shrink-0">
          <Edit3 className="size-5" />
        </div>
        <div className="min-w-0">
          <h2 className="text-base md:text-lg font-black text-dark-blue dark:text-white leading-none truncate">
            {isEdit ? "Chỉnh sửa câu hỏi" : "Soạn câu hỏi mới"}
          </h2>
          <p className="text-[11px] text-gray-navy font-bold tracking-wide mt-1">
            Cập nhật nội dung & thuộc tính câu hỏi
          </p>
        </div>

        <div className="ml-2 md:ml-4 pl-3 md:pl-4 border-l border-gray-100 dark:border-white/10">
          <Controller
            control={control}
            name="lesson_id"
            render={({ field }) => (
              <LessonSelector
                value={field.value}
                onChange={(newLessonId) => field.onChange(newLessonId)}
              />
            )}
          />
        </div>
      </div>

      <div className="flex items-center gap-4 md:gap-6 ml-auto">
        <div className="flex items-center gap-1 bg-gray-50 dark:bg-white/5 p-1 rounded-2xl border border-gray-200/40 dark:border-white/5">
          <button
            type="button"
            onClick={() => onChangeViewMode("editor")}
            className={`flex items-center gap-2 px-3 md:px-4 py-2 rounded-xl text-xs font-bold transition-all ${
              viewMode === "editor"
                ? "bg-white dark:bg-white/15 text-primary shadow-sm"
                : "text-gray-navy hover:text-dark-blue dark:hover:text-white"
            }`}
          >
            <Edit3 className="size-3.5" />{" "}
            <span className="hidden sm:inline">Chỉ soạn thảo</span>
          </button>
          <button
            type="button"
            onClick={() => onChangeViewMode("split")}
            className={`flex items-center gap-2 px-3 md:px-4 py-2 rounded-xl text-xs font-bold transition-all ${
              viewMode === "split"
                ? "bg-white dark:bg-white/15 text-primary shadow-sm"
                : "text-gray-navy hover:text-dark-blue dark:hover:text-white"
            }`}
          >
            <Columns className="size-3.5" />{" "}
            <span className="hidden sm:inline">Chia đôi</span>
          </button>
          <button
            type="button"
            onClick={() => onChangeViewMode("preview")}
            className={`flex items-center gap-2 px-3 md:px-4 py-2 rounded-xl text-xs font-bold transition-all ${
              viewMode === "preview"
                ? "bg-white dark:bg-white/15 text-primary shadow-sm"
                : "text-gray-navy hover:text-dark-blue dark:hover:text-white"
            }`}
          >
            <Eye className="size-3.5" />{" "}
            <span className="hidden sm:inline">Xem trước</span>
          </button>
        </div>

        <button
          type="button"
          onClick={onClose}
          className="size-10 rounded-2xl hover:bg-gray-100 dark:hover:bg-white/5 transition-all flex items-center justify-center text-gray-navy hover:text-dark-blue dark:hover:text-white border border-transparent hover:border-gray-200/50 dark:hover:border-white/10 shrink-0"
        >
          <X className="size-5" />
        </button>
      </div>
    </div>
  );
}
