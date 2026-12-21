"use client";

import { useState, useCallback, useMemo, useEffect } from "react";
import { useRouter } from "next/navigation";

import {
  usePaginatedQuestions,
  useDeleteQuestion,
  useBulkDeleteQuestions,
} from "@/lib/queries";
import type { QuestionOut } from "@/lib/types";
import type { PoolType } from "@/features/questions/types";
import { useDebounce } from "@/hooks/use-debounce";

export type DifficultyFilterValue = "ALL" | "EASY" | "MEDIUM" | "HARD";

export interface PoolCounts {
  PRACTICE: number;
  EXAM: number;
  GAME: number;
}

export interface DifficultyCounts {
  ALL: number;
  EASY: number;
  MEDIUM: number;
  HARD: number;
}

export function useLessonQuestionsTab(lessonId: string) {
  const router = useRouter();
  const [activePoolType, setActivePoolType] = useState<PoolType>("PRACTICE");
  const [searchQuery, setSearchQuery] = useState("");
  const debouncedSearch = useDebounce(searchQuery.trim(), 400);

  const [page, setPage] = useState(1);
  const pageSize = 10;
  const [difficultyFilter, setDifficultyFilter] =
    useState<DifficultyFilterValue>("ALL");

  useEffect(() => {
    setPage(1);
  }, [activePoolType, difficultyFilter, debouncedSearch]);

  const {
    data: paginatedData,
    isLoading: isLoadingQuestions,
    isPlaceholderData,
  } = usePaginatedQuestions({
    lesson_id: lessonId,
    pool_type: activePoolType,
    difficulty: difficultyFilter === "ALL" ? undefined : difficultyFilter,
    search: debouncedSearch || undefined,
    page,
    page_size: pageSize,
  });

  const questions = useMemo(() => paginatedData?.items || [], [paginatedData]);
  const totalCount = paginatedData?.total || 0;
  const totalPages = paginatedData?.total_pages || 1;

  // Lightweight queries for pool badge counts
  const { data: practiceCountData } = usePaginatedQuestions({
    lesson_id: lessonId,
    pool_type: "PRACTICE",
    search: debouncedSearch || undefined,
    page: 1,
    page_size: 1,
  });
  const { data: examCountData } = usePaginatedQuestions({
    lesson_id: lessonId,
    pool_type: "EXAM",
    search: debouncedSearch || undefined,
    page: 1,
    page_size: 1,
  });
  const { data: gameCountData } = usePaginatedQuestions({
    lesson_id: lessonId,
    pool_type: "GAME",
    search: debouncedSearch || undefined,
    page: 1,
    page_size: 1,
  });

  const poolCounts = useMemo<PoolCounts>(
    () => ({
      PRACTICE: practiceCountData?.total ?? 0,
      EXAM: examCountData?.total ?? 0,
      GAME: gameCountData?.total ?? 0,
    }),
    [practiceCountData?.total, examCountData?.total, gameCountData?.total]
  );

  // Difficulty counts under current pool
  const { data: easyCountData } = usePaginatedQuestions({
    lesson_id: lessonId,
    pool_type: activePoolType,
    difficulty: "EASY",
    search: debouncedSearch || undefined,
    page: 1,
    page_size: 1,
  });
  const { data: mediumCountData } = usePaginatedQuestions({
    lesson_id: lessonId,
    pool_type: activePoolType,
    difficulty: "MEDIUM",
    search: debouncedSearch || undefined,
    page: 1,
    page_size: 1,
  });
  const { data: hardCountData } = usePaginatedQuestions({
    lesson_id: lessonId,
    pool_type: activePoolType,
    difficulty: "HARD",
    search: debouncedSearch || undefined,
    page: 1,
    page_size: 1,
  });

  const difficultyCounts = useMemo<DifficultyCounts>(
    () => ({
      ALL: poolCounts[activePoolType] || 0,
      EASY: easyCountData?.total ?? 0,
      MEDIUM: mediumCountData?.total ?? 0,
      HARD: hardCountData?.total ?? 0,
    }),
    [
      activePoolType,
      poolCounts,
      easyCountData?.total,
      mediumCountData?.total,
      hardCountData?.total,
    ]
  );

  const [explainingQuestion, setExplainingQuestion] =
    useState<QuestionOut | null>(null);
  const [showBulkModal, setShowBulkModal] = useState(false);
  const [showPdfModal, setShowPdfModal] = useState(false);
  const [deletingQuestion, setDeletingQuestion] = useState<QuestionOut | null>(
    null
  );
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
  const [showBulkDeleteConfirm, setShowBulkDeleteConfirm] = useState(false);

  const deleteMut = useDeleteQuestion();
  const bulkDeleteMut = useBulkDeleteQuestions();

  useEffect(() => {
    setSelectedIds(new Set());
  }, [activePoolType, difficultyFilter, debouncedSearch, page]);

  const handlePoolChange = useCallback((pool: PoolType) => {
    setActivePoolType(pool);
    setDifficultyFilter("ALL");
  }, []);

  const handleEdit = useCallback(
    (q: QuestionOut) => {
      router.push(`/teacher/lessons/${lessonId}/questions/${q.id}/edit`);
    },
    [router, lessonId]
  );

  const handleDelete = useCallback((q: QuestionOut) => {
    setDeletingQuestion(q);
  }, []);

  const handleExplain = useCallback((q: QuestionOut) => {
    setExplainingQuestion(q);
  }, []);

  const handleCloseExplain = useCallback(() => {
    setExplainingQuestion(null);
  }, []);

  const handleClearSearch = useCallback(() => {
    setSearchQuery("");
  }, []);

  const handleClearDifficulty = useCallback(() => {
    setDifficultyFilter("ALL");
  }, []);

  const handleToggleSelect = useCallback((q: QuestionOut) => {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(q.id)) {
        next.delete(q.id);
      } else {
        next.add(q.id);
      }
      return next;
    });
  }, []);

  const isAllSelected =
    questions.length > 0 && selectedIds.size === questions.length;

  const handleSelectAll = useCallback(() => {
    if (isAllSelected) {
      setSelectedIds(new Set());
    } else {
      setSelectedIds(new Set(questions.map((q) => q.id)));
    }
  }, [isAllSelected, questions]);

  const handleClearSelection = useCallback(() => {
    setSelectedIds(new Set());
  }, []);

  const handleDeleteConfirm = useCallback(async () => {
    if (!deletingQuestion) return;
    try {
      await deleteMut.mutateAsync(deletingQuestion.id);
    } catch (err) {
      console.error("Delete failed", err);
    } finally {
      setDeletingQuestion(null);
    }
  }, [deletingQuestion, deleteMut]);

  const handleBulkDeleteConfirm = useCallback(async () => {
    if (selectedIds.size === 0) return;
    try {
      await bulkDeleteMut.mutateAsync(Array.from(selectedIds));
      setSelectedIds(new Set());
      setShowBulkDeleteConfirm(false);
    } catch (err) {
      console.error("Bulk delete failed", err);
    }
  }, [selectedIds, bulkDeleteMut]);

  const handlePrevPage = useCallback(() => {
    setPage((p) => Math.max(1, p - 1));
  }, []);

  const handleNextPage = useCallback(() => {
    setPage((p) => (p < totalPages ? p + 1 : p));
  }, [totalPages]);

  return {
    activePoolType,
    handlePoolChange,
    searchQuery,
    setSearchQuery,
    debouncedSearch,
    handleClearSearch,
    difficultyFilter,
    setDifficultyFilter,
    handleClearDifficulty,
    page,
    totalCount,
    totalPages,
    isPlaceholderData,
    handlePrevPage,
    handleNextPage,
    questions,
    isLoadingQuestions,
    poolCounts,
    difficultyCounts,
    explainingQuestion,
    handleExplain,
    handleCloseExplain,
    showBulkModal,
    setShowBulkModal,
    showPdfModal,
    setShowPdfModal,
    deletingQuestion,
    setDeletingQuestion,
    isDeleting: deleteMut.isPending,
    handleDelete,
    handleDeleteConfirm,
    selectedIds,
    isAllSelected,
    handleToggleSelect,
    handleSelectAll,
    handleClearSelection,
    showBulkDeleteConfirm,
    setShowBulkDeleteConfirm,
    isBulkDeleting: bulkDeleteMut.isPending,
    handleBulkDeleteConfirm,
    handleEdit,
    handleAddClick: () => router.push(`/teacher/lessons/${lessonId}/questions/new`),
  };
}
