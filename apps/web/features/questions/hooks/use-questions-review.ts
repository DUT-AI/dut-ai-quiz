import { useState } from "react";
import { usePaginatedQuestions, useLessons } from "@/lib/queries";

export function useQuestionsReview(importSessionId?: string) {
  const [page, setPage] = useState(1);
  const limit = 10;
  const offset = (page - 1) * limit;

  // Filters
  const [lessonId, setLessonId] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [poolType, setPoolType] = useState("");
  const [relatedQuestionsOnly, setRelatedQuestionsOnly] = useState(false);

  const { data: lessons = [] } = useLessons();

  const {
    data,
    isLoading,
    isPlaceholderData,
    refetch,
    isError,
  } = usePaginatedQuestions({
    status: "DRAFT",
    import_session_id: importSessionId,
    lesson_id: lessonId || undefined,
    difficulty: difficulty || undefined,
    pool_type: poolType || undefined,
    related_questions: relatedQuestionsOnly || undefined,
    page,
    page_size: limit,
  });

  const questions = data?.items ?? [];
  if (page > 1 && data && page > data.total_pages) {
    setPage(Math.max(1, data.total_pages));
  }

  const handleNextPage = () => {
    if (page < (data?.total_pages ?? 0)) {
      setPage((prev) => prev + 1);
    }
  };

  const handlePrevPage = () => {
    setPage((prev) => Math.max(1, prev - 1));
  };

  const handleResetFilters = () => {
    setLessonId("");
    setDifficulty("");
    setPoolType("");
    setRelatedQuestionsOnly(false);
    setPage(1);
  };

  return {
    page,
    offset,
    lessonId,
    setLessonId: (value: string) => { setPage(1); setLessonId(value); },
    difficulty,
    setDifficulty: (value: string) => { setPage(1); setDifficulty(value); },
    poolType,
    setPoolType: (value: string) => { setPage(1); setPoolType(value); },
    relatedQuestionsOnly,
    setRelatedQuestionsOnly: (value: boolean) => { setPage(1); setRelatedQuestionsOnly(value); },
    lessons,
    questions,
    totalCount: data?.total ?? 0,
    isError,
    isLoading,
    isPlaceholderData,
    refetch,
    handleNextPage,
    handlePrevPage,
    handleResetFilters,
  };
}
