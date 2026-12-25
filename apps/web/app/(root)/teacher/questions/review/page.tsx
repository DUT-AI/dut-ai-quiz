"use client";

import React from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  ReviewHeader,
  ReviewFilterBar,
  ReviewLoadingState,
  ReviewEmptyState,
  ReviewQuestionCard,
  ReviewPagination,
} from "@/features/questions/components";
import { useQuestionsReview } from "@/features/questions/hooks/use-questions-review";

export default function QuestionsReviewPage() {
  return (
    <React.Suspense fallback={<ReviewLoadingState />}>
      <QuestionsReview />
    </React.Suspense>
  );
}

function QuestionsReview() {
  const sessionId = useSearchParams().get("import_session_id") || undefined;
  const {
    page,
    offset,
    lessonId,
    setLessonId,
    difficulty,
    setDifficulty,
    poolType,
    setPoolType,
    relatedQuestionsOnly,
    setRelatedQuestionsOnly,
    lessons,
    questions,
    totalCount,
    isLoading,
    isError,
    isPlaceholderData,
    refetch,
    handleNextPage,
    handlePrevPage,
    handleResetFilters,
  } = useQuestionsReview(sessionId);

  return (
    <div className="space-y-8 animate-in fade-in duration-500 text-left">
      <ReviewHeader count={totalCount} />
      {sessionId && (
        <div className="flex flex-wrap items-center justify-between gap-3 text-sm">
          <span>Câu hỏi từ tài liệu vừa nhập</span>
          <Link className="font-semibold text-primary underline" href="/teacher/questions/review">
            Xem tất cả câu hỏi chờ duyệt
          </Link>
        </div>
      )}

      <ReviewFilterBar
        lessonId={lessonId}
        setLessonId={setLessonId}
        difficulty={difficulty}
        setDifficulty={setDifficulty}
        poolType={poolType}
        setPoolType={setPoolType}
        relatedQuestionsOnly={relatedQuestionsOnly}
        setRelatedQuestionsOnly={setRelatedQuestionsOnly}
        lessons={lessons}
        onReset={handleResetFilters}
      />

      {isLoading ? (
        <ReviewLoadingState />
      ) : isError ? (
        <p role="alert">Không tải được hàng đợi duyệt. <button className="underline" onClick={() => refetch()}>Thử lại</button></p>
      ) : questions.length === 0 ? (
        <ReviewEmptyState />
      ) : (
        <div className="space-y-6">
          {questions.map((q: any, qIdx: number) => (
            <ReviewQuestionCard
              key={q.id}
              question={q}
              index={offset + qIdx + 1}
              lessons={lessons}
              onSuccess={refetch}
            />
          ))}

          <ReviewPagination
            page={page}
            isPrevDisabled={page === 1 || isPlaceholderData}
            isNextDisabled={offset + questions.length >= totalCount || isPlaceholderData}
            onPrev={handlePrevPage}
            onNext={handleNextPage}
          />
        </div>
      )}
    </div>
  );
}
