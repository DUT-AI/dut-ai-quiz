"use client";

import React from "react";
import { AnimatePresence } from "framer-motion";

import { PdfImport } from "@/components/pdf-import";
import { useAuth } from "@/context/auth-context";
import { ConfirmModal } from "@/components/molecules/confirm-modal";
import { ReviewPagination } from "@/features/questions/components/review-pagination";
import {
  AIExplanationModal,
  BulkQuestionModal,
  QuestionsList,
} from "@/features/questions/components";

import { useLessonQuestionsTab } from "../hooks/use-lesson-questions-tab";
import { QuestionsTabHeader } from "./questions-tab-header";
import { QuestionsTabFilters } from "./questions-tab-filters";
import { QuestionsBulkToolbar } from "./questions-bulk-toolbar";

interface QuestionsTabProps {
  lessonId: string;
  isAdminView?: boolean;
  lessonName?: string;
}

export function QuestionsTab({
  lessonId,
  isAdminView = false,
  lessonName,
}: QuestionsTabProps) {
  const { canManageQuestions } = useAuth();
  const isTeacher = isAdminView && canManageQuestions;

  const {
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
    isDeleting,
    handleDelete,
    handleDeleteConfirm,
    selectedIds,
    isAllSelected,
    handleToggleSelect,
    handleSelectAll,
    handleClearSelection,
    showBulkDeleteConfirm,
    setShowBulkDeleteConfirm,
    isBulkDeleting,
    handleBulkDeleteConfirm,
    handleEdit,
    handleAddClick,
  } = useLessonQuestionsTab(lessonId);

  return (
    <div className="space-y-8 text-left">
      {isTeacher && (
        <QuestionsTabHeader
          lessonId={lessonId}
          lessonName={lessonName}
          activePoolType={activePoolType}
          isTeacher={isTeacher}
          questionsCount={totalCount}
          onAddClick={handleAddClick}
          onBulkClick={() => setShowBulkModal(true)}
          onPdfClick={() => setShowPdfModal(true)}
        />
      )}

      <QuestionsTabFilters
        isTeacher={isTeacher}
        totalCount={totalCount}
        activePoolType={activePoolType}
        onPoolChange={handlePoolChange}
        poolCounts={poolCounts}
        difficultyFilter={difficultyFilter}
        onDifficultyChange={setDifficultyFilter}
        difficultyCounts={difficultyCounts}
        searchQuery={searchQuery}
        onSearchChange={setSearchQuery}
        onClearSearch={handleClearSearch}
      />

      {isTeacher && (
        <QuestionsBulkToolbar
          totalOnPage={questions.length}
          selectedCount={selectedIds.size}
          isAllSelected={isAllSelected}
          onSelectAll={handleSelectAll}
          onClearSelection={handleClearSelection}
          onBulkDeleteClick={() => setShowBulkDeleteConfirm(true)}
        />
      )}

      <QuestionsList
        isLoading={isLoadingQuestions}
        questions={questions}
        activePoolType={activePoolType}
        isTeacher={isTeacher}
        onExplain={handleExplain}
        onEdit={handleEdit}
        onDelete={handleDelete}
        searchQuery={debouncedSearch}
        onClearSearch={handleClearSearch}
        difficultyFilter={difficultyFilter}
        onClearDifficulty={handleClearDifficulty}
        selectedIds={selectedIds}
        onToggleSelect={handleToggleSelect}
      />

      {totalPages > 1 && (
        <ReviewPagination
          page={page}
          isPrevDisabled={page === 1 || isPlaceholderData}
          isNextDisabled={page >= totalPages || isPlaceholderData}
          onPrev={handlePrevPage}
          onNext={handleNextPage}
        />
      )}

      <AnimatePresence>
        {explainingQuestion && (
          <AIExplanationModal
            question={explainingQuestion}
            onClose={handleCloseExplain}
          />
        )}

        {showBulkModal && (
          <BulkQuestionModal
            lessonId={lessonId}
            poolType={activePoolType}
            onClose={() => setShowBulkModal(false)}
            onSuccess={() => {}}
          />
        )}

        {showPdfModal && (
          <PdfImport
            lessonId={lessonId}
            onClose={() => setShowPdfModal(false)}
            onSuccess={() => setShowPdfModal(false)}
          />
        )}
      </AnimatePresence>

      <ConfirmModal
        isOpen={!!deletingQuestion}
        title="Xóa câu hỏi"
        description="Bạn có chắc chắn muốn xóa câu hỏi này không?"
        confirmLabel="Xóa ngay"
        cancelLabel="Hủy"
        variant="danger"
        isLoading={isDeleting}
        onConfirm={handleDeleteConfirm}
        onCancel={() => setDeletingQuestion(null)}
      />

      <ConfirmModal
        isOpen={showBulkDeleteConfirm}
        title="Xóa hàng loạt câu hỏi"
        description={`Bạn có chắc chắn muốn xóa vĩnh viễn ${selectedIds.size} câu hỏi đã chọn không? Thao tác này không thể hoàn tác.`}
        confirmLabel={`Xóa ${selectedIds.size} câu hỏi`}
        cancelLabel="Hủy"
        variant="danger"
        isLoading={isBulkDeleting}
        onConfirm={handleBulkDeleteConfirm}
        onCancel={() => setShowBulkDeleteConfirm(false)}
      />
    </div>
  );
}
