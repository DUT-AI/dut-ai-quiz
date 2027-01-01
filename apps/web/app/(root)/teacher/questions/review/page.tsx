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
import { Button } from "@/components/ui/button";
import { ConfirmModal } from "@/components/molecules/confirm-modal";
import { CheckCheck, Loader2 } from "lucide-react";

export default function QuestionsReviewPage() {
  return (
    <React.Suspense fallback={<ReviewLoadingState />}>
      <ReviewScope />
    </React.Suspense>
  );
}

function ReviewScope() {
  const sessionId = useSearchParams().get("import_session_id") || undefined;
  return <QuestionsReview key={sessionId} sessionId={sessionId} />;
}

function QuestionsReview({ sessionId }: { sessionId?: string }) {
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
    selection,
  } = useQuestionsReview(sessionId);
  const { selected, pending, selecting } = selection;
  const disabled = pending || selecting;

  return (
    <div className="space-y-8 animate-in fade-in duration-500 text-left">
      <ReviewHeader count={totalCount} />
      {sessionId && (
        <div className="flex flex-wrap items-center justify-between gap-3 text-sm">
          <span>Câu hỏi trong đợt nhập</span>
          <Link className="font-semibold text-primary underline" href="/teacher/questions/review">
            Xem tất cả câu hỏi chờ duyệt
          </Link>
        </div>
      )}

      <fieldset disabled={disabled} className="min-w-0">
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
      </fieldset>

      {isLoading ? (
        <ReviewLoadingState />
      ) : isError ? (
        <p role="alert">Không tải được hàng đợi duyệt. <button className="underline" onClick={() => refetch()}>Thử lại</button></p>
      ) : questions.length === 0 ? (
        <ReviewEmptyState />
      ) : (
        <div className="space-y-6">
          <div className="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-3 shadow-sm dark:border-white/10 dark:bg-zinc-900">
            <div className="flex flex-wrap items-center gap-3">
              <Button variant="outline" disabled={disabled} onClick={() => selection.toggle(questions)}>
                {selection.allOnPage ? "Bỏ chọn trang này" : "Chọn cả trang"}
              </Button>
              {selection.canSelectAll && (
                <Button variant="ghost" disabled={disabled} onClick={selection.selectAll}>
                  {selecting ? "Đang chọn…" : totalCount > selection.maxSelection
                    ? `Chọn ${selection.maxSelection} câu đầu`
                    : `Chọn tất cả ${totalCount} câu`}
                </Button>
              )}
              <span role="status" className="text-sm font-semibold">Đã chọn {selected.size} câu</span>
            </div>
            <div className="flex items-center gap-2">
              {selected.size > 0 && (
                <Button variant="ghost" disabled={disabled} onClick={selection.clearSelection}>Bỏ chọn hết</Button>
              )}
              <Button disabled={disabled || !selected.size} onClick={() => selection.setConfirming(true)}>
                {pending ? <Loader2 className="size-4 animate-spin" /> : <CheckCheck className="size-4" />}
                Duyệt hàng loạt
              </Button>
            </div>
          </div>
          <fieldset disabled={disabled} className="min-w-0 space-y-6">
            {questions.map((q, qIdx) => (
              <ReviewQuestionCard
                key={q.id}
                question={q}
                index={offset + qIdx + 1}
                lessons={lessons}
                edits={selection.edits[q.id] ?? {}}
                onEdit={changes => selection.edit(q.id, changes)}
                selected={selected.has(q.id)}
                onSelect={() => selection.toggle([q])}
                error={selection.errors[q.id]}
                onSuccess={stillDraft => {
                  selection.finishCard(q.id, stillDraft);
                  void refetch();
                }}
              />
            ))}
          </fieldset>

          <ReviewPagination
            page={page}
            isPrevDisabled={page === 1 || isPlaceholderData || disabled}
            isNextDisabled={offset + questions.length >= totalCount || isPlaceholderData || disabled}
            onPrev={handlePrevPage}
            onNext={handleNextPage}
          />
        </div>
      )}
      <ConfirmModal
        isOpen={selection.confirming}
        title="Duyệt hàng loạt"
        description={`Đưa ${selected.size} câu đã chọn vào Ngân hàng câu hỏi, bao gồm các chỉnh sửa chưa lưu? Câu chưa đủ điều kiện sẽ ở lại hàng đợi.`}
        confirmLabel={`Duyệt ${selected.size} câu`}
        cancelLabel="Quay lại"
        isLoading={pending}
        onCancel={() => { if (!pending) selection.setConfirming(false); }}
        onConfirm={selection.approve}
      />
    </div>
  );
}
