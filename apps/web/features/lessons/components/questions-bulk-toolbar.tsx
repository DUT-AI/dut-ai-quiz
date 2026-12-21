"use client";

import React from "react";
import { Trash2, Check } from "lucide-react";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

interface QuestionsBulkToolbarProps {
  totalOnPage: number;
  selectedCount: number;
  isAllSelected: boolean;
  onSelectAll: () => void;
  onClearSelection: () => void;
  onBulkDeleteClick: () => void;
}

export function QuestionsBulkToolbar({
  totalOnPage,
  selectedCount,
  isAllSelected,
  onSelectAll,
  onClearSelection,
  onBulkDeleteClick,
}: QuestionsBulkToolbarProps) {
  if (totalOnPage === 0) return null;

  return (
    <div className="flex flex-wrap items-center justify-between gap-3 p-3.5 bg-slate-50 dark:bg-zinc-900/90 rounded-2xl border border-slate-200/60 dark:border-zinc-800 transition-all">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onSelectAll}
          disabled={totalOnPage === 0}
          className="flex items-center gap-2.5 text-xs font-bold text-slate-700 dark:text-zinc-200 hover:text-primary transition-colors cursor-pointer select-none disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <div
            className={cn(
              "size-5 rounded-lg border-2 flex items-center justify-center transition-all",
              isAllSelected
                ? "bg-primary border-primary text-white"
                : selectedCount > 0
                ? "bg-primary/20 border-primary text-primary"
                : "border-slate-300 dark:border-zinc-600 bg-white dark:bg-zinc-800"
            )}
          >
            {isAllSelected && <Check className="size-3.5 stroke-[3]" />}
            {selectedCount > 0 && !isAllSelected && (
              <div className="size-2 bg-primary rounded-sm" />
            )}
          </div>
          <span>
            {isAllSelected
              ? "Bỏ chọn tất cả trang này"
              : `Chọn tất cả trang này (${totalOnPage})`}
          </span>
        </button>

        {selectedCount > 0 && (
          <span className="text-xs px-2.5 py-1 rounded-lg bg-primary/10 text-primary font-black animate-in fade-in zoom-in-95 duration-150">
            Đã chọn {selectedCount} câu
          </span>
        )}
      </div>

      <div className="flex items-center gap-2">
        {selectedCount > 0 && (
          <>
            <button
              type="button"
              onClick={onClearSelection}
              className="text-xs font-bold text-slate-500 hover:text-slate-800 dark:hover:text-white px-3 py-1.5 rounded-xl transition-colors cursor-pointer"
            >
              Hủy chọn
            </button>
            <Button
              size="sm"
              onClick={onBulkDeleteClick}
              className="flex items-center gap-2 text-xs font-black uppercase tracking-wider bg-red hover:bg-red/90 text-white h-9 px-4 rounded-xl shadow-md shadow-red/20 transition-all cursor-pointer active:scale-95"
            >
              <Trash2 className="size-3.5" />
              <span>Xóa {selectedCount} câu hỏi</span>
            </Button>
          </>
        )}
      </div>
    </div>
  );
}
