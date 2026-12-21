"use client";

import { BookOpenCheck, GraduationCap, Users } from "lucide-react";

interface TeacherHomeworksStatsProps {
  isLoading: boolean;
  totalHomeworks: number;
  totalSubmissions: number;
  lessonsWithHomeworks: number;
  totalLessons: number;
}

export function TeacherHomeworksStats({
  isLoading,
  totalHomeworks,
  totalSubmissions,
  lessonsWithHomeworks,
  totalLessons,
}: TeacherHomeworksStatsProps) {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
      <div className="p-5 rounded-2xl bg-white dark:bg-navy-blue border border-gray-200 dark:border-white/10 shadow-sm flex items-center justify-between">
        <div className="space-y-1">
          <p className="text-xs font-bold uppercase tracking-wider text-gray-navy/80 dark:text-light-blue/70">
            Tổng số bài tập
          </p>
          <p className="text-2xl font-black text-dark-blue dark:text-white">
            {isLoading ? "..." : totalHomeworks} bài tập
          </p>
        </div>
        <div className="size-12 rounded-xl bg-primary/10 dark:bg-emerald-500/10 text-primary dark:text-emerald-400 flex items-center justify-center border border-primary/20">
          <BookOpenCheck className="size-6" />
        </div>
      </div>

      <div className="p-5 rounded-2xl bg-white dark:bg-navy-blue border border-gray-200 dark:border-white/10 shadow-sm flex items-center justify-between">
        <div className="space-y-1">
          <p className="text-xs font-bold uppercase tracking-wider text-gray-navy/80 dark:text-light-blue/70">
            Tổng lượt học viên đã nộp
          </p>
          <p className="text-2xl font-black text-dark-blue dark:text-white">
            {isLoading ? "..." : totalSubmissions} lượt nộp
          </p>
        </div>
        <div className="size-12 rounded-xl bg-indigo-500/10 dark:bg-indigo-500/20 text-indigo-650 dark:text-indigo-400 flex items-center justify-center border border-indigo-500/20">
          <Users className="size-6" />
        </div>
      </div>

      <div className="p-5 rounded-2xl bg-white dark:bg-navy-blue border border-gray-200 dark:border-white/10 shadow-sm flex items-center justify-between">
        <div className="space-y-1">
          <p className="text-xs font-bold uppercase tracking-wider text-gray-navy/80 dark:text-light-blue/70">
            Bài học có bài tập
          </p>
          <p className="text-2xl font-black text-dark-blue dark:text-white">
            {isLoading ? "..." : `${lessonsWithHomeworks} / ${totalLessons}`} bài học
          </p>
        </div>
        <div className="size-12 rounded-xl bg-amber-500/10 dark:bg-amber-500/20 text-amber-600 dark:text-amber-400 flex items-center justify-center border border-amber-500/20">
          <GraduationCap className="size-6" />
        </div>
      </div>
    </div>
  );
}
