"use client";

import React, { useState } from "react";
import Link from "next/link";
import { ArrowLeft, Download, Loader2 } from "lucide-react";
import { Lesson } from "../types";
import { LessonNavBar } from "./lesson-nav-bar";
import { apiFetch } from "@/lib/api";
import { toast } from "sonner";

interface LessonHeaderProps {
  lesson: Partial<Lesson>;
  backUrl?: string;
  showPdfDownload?: boolean;
}

export function LessonHeader({
  lesson,
  backUrl = "/lessons",
  showPdfDownload = true,
}: LessonHeaderProps) {
  const [isDownloadingPdf, setIsDownloadingPdf] = useState(false);

  const downloadPdf = async () => {
    if (!lesson.slug || isDownloadingPdf) return;
    setIsDownloadingPdf(true);
    try {
      const response = await apiFetch(
        `/api/v1/lessons/by-slug/${encodeURIComponent(lesson.slug)}/pdf`
      );
      if (!response.ok) {
        const errorBody = await response.json().catch(() => null);
        throw new Error(errorBody?.detail || "Không thể tải PDF lesson.");
      }

      const blob = await response.blob();
      const objectUrl = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = objectUrl;
      link.download = `${lesson.slug}.pdf`;
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(objectUrl), 1000);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Không thể tải PDF lesson.");
    } finally {
      setIsDownloadingPdf(false);
    }
  };

  return (
    <>
      {/* Top Action Row: Back button & Lesson Navigation Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6 relative z-40">
        <Link
          href={backUrl}
          className="inline-flex items-center gap-2 text-primary font-bold hover:gap-3 transition-all group shrink-0"
        >
          <ArrowLeft className="size-5" />
          Quay lại danh sách bài học
        </Link>

        {/* 3 Lesson Navigation Buttons (Prev - Dropdown - Next) */}
        <div className="flex flex-wrap items-center justify-start sm:justify-end gap-3 relative z-40">
          {showPdfDownload && (
            <button
              type="button"
              onClick={downloadPdf}
              disabled={isDownloadingPdf || !lesson.slug}
              className="inline-flex items-center gap-2 rounded-xl border border-primary/30 bg-primary/5 px-4 py-2 text-sm font-bold text-primary transition-colors hover:bg-primary/10 disabled:cursor-wait disabled:opacity-60"
            >
              {isDownloadingPdf ? (
                <Loader2 className="size-4 animate-spin" />
              ) : (
                <Download className="size-4" />
              )}
              {isDownloadingPdf ? "Đang tạo PDF…" : "Tải PDF"}
            </button>
          )}
          <LessonNavBar currentLesson={lesson} />
        </div>
      </div>

      {/* Lesson Header */}
      <div className="flex flex-col lg:flex-row justify-between items-start lg:items-end gap-6 mb-8">
        <div>
          <span className="text-xs font-black text-primary uppercase tracking-[0.3em] mb-2 block">
            BÀI HỌC {lesson.order}
          </span>
          <h1 className="text-4xl md:text-5xl font-black text-dark-blue dark:text-white mb-4">
            {lesson.name}
          </h1>
          <p className="text-lg text-gray-navy dark:text-light-blue max-w-3xl opacity-75 leading-relaxed font-medium">
            {lesson.description || "Tìm hiểu sâu kiến thức lý thuyết và làm bài tập thực hành."}
          </p>
        </div>
      </div>
    </>
  );
}
