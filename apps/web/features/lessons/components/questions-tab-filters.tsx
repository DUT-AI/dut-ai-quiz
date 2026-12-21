"use client";

import React from "react";

import type { PoolType } from "@/features/questions/types";
import { DifficultyFilter } from "@/features/questions/components";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { SearchBar } from "@/components/ui/search-bar";
import type {
  DifficultyCounts,
  DifficultyFilterValue,
  PoolCounts,
} from "../hooks/use-lesson-questions-tab";

interface QuestionsTabFiltersProps {
  isTeacher: boolean;
  totalCount: number;
  activePoolType: PoolType;
  onPoolChange: (pool: PoolType) => void;
  poolCounts: PoolCounts;
  difficultyFilter: DifficultyFilterValue;
  onDifficultyChange: (val: DifficultyFilterValue) => void;
  difficultyCounts: DifficultyCounts;
  searchQuery: string;
  onSearchChange: (val: string) => void;
  onClearSearch: () => void;
}

export function QuestionsTabFilters({
  isTeacher,
  totalCount,
  activePoolType,
  onPoolChange,
  poolCounts,
  difficultyFilter,
  onDifficultyChange,
  difficultyCounts,
  searchQuery,
  onSearchChange,
  onClearSearch,
}: QuestionsTabFiltersProps) {
  const filterControls = (
    <div
      className={
        isTeacher
          ? "flex flex-col sm:flex-row items-center gap-3 w-full lg:w-auto"
          : "flex flex-col sm:flex-row items-center gap-3 w-full sm:w-auto"
      }
    >
      <div className="w-full sm:w-44 shrink-0">
        <DifficultyFilter
          value={difficultyFilter}
          onChange={onDifficultyChange}
          counts={difficultyCounts}
        />
      </div>

      <SearchBar
        value={searchQuery}
        onChange={(e) => onSearchChange(e.target.value)}
        onClear={onClearSearch}
        placeholder="Tìm kiếm câu hỏi..."
        containerClassName="w-full sm:max-w-xs"
      />
    </div>
  );

  if (!isTeacher) {
    return (
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2">
        <div className="space-y-1">
          <h2 className="text-xl font-black text-slate-800 dark:text-white tracking-tight">
            Danh sách câu hỏi luyện tập
          </h2>
          <p className="text-xs text-slate-500 dark:text-zinc-400">
            Hiện có <span className="font-extrabold text-primary">{totalCount}</span> câu hỏi được tìm thấy.
          </p>
        </div>

        {filterControls}
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-4 pb-4 border-b border-slate-100 dark:border-zinc-800/80">
      <div className="flex flex-col lg:flex-row lg:items-center lg:flex-wrap justify-between gap-4">
        <Tabs
          value={activePoolType}
          onValueChange={(val) => onPoolChange(val as PoolType)}
          className="w-full lg:w-auto"
        >
          <TabsList className="bg-slate-100/80 dark:bg-zinc-900 border-none p-1 rounded-2xl">
            <TabsTrigger
              value="PRACTICE"
              className="flex items-center gap-2 rounded-xl px-5 py-2 text-xs font-black uppercase tracking-wider"
            >
              <span>🏋️</span>
              <span>Luyện tập</span>
              <span className="ml-1.5 px-1.5 py-0.5 rounded-md bg-slate-200/60 dark:bg-zinc-800 text-[10px] opacity-80">
                {poolCounts.PRACTICE}
              </span>
            </TabsTrigger>
            <TabsTrigger
              value="EXAM"
              className="flex items-center gap-2 rounded-xl px-5 py-2 text-xs font-black uppercase tracking-wider"
            >
              <span>📝</span>
              <span>Kiểm tra</span>
              <span className="ml-1.5 px-1.5 py-0.5 rounded-md bg-slate-200/60 dark:bg-zinc-800 text-[10px] opacity-80">
                {poolCounts.EXAM}
              </span>
            </TabsTrigger>
            <TabsTrigger
              value="GAME"
              className="flex items-center gap-2 rounded-xl px-5 py-2 text-xs font-black uppercase tracking-wider"
            >
              <span>🎮</span>
              <span>Trò chơi</span>
              <span className="ml-1.5 px-1.5 py-0.5 rounded-md bg-slate-200/60 dark:bg-zinc-800 text-[10px] opacity-80">
                {poolCounts.GAME}
              </span>
            </TabsTrigger>
          </TabsList>
        </Tabs>

        {filterControls}
      </div>
    </div>
  );
}
