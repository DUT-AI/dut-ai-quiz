"use client";

import { useState } from "react";
import { toast } from "sonner";

import {
  useApproveQuestion,
  useRejectQuestion,
  useUpdateQuestion,
  useRegenerateSolution,
} from "@/lib/queries";
import { getErrorMessage } from "@/lib/api";
import type { QuestionOptionOut, QuestionOut } from "@/lib/types";

export type ReviewDifficulty = "EASY" | "MEDIUM" | "HARD";
export type ReviewPoolType = "PRACTICE" | "EXAM" | "GAME";

export type ReviewQuestion = QuestionOut & {
  duplicate_status?: string | null;
};

function approvalOptions(options: QuestionOptionOut[]) {
  return options.map((o) => ({
    id: o.id,
    text: o.text,
    is_correct: !!o.is_correct,
    fixed: !!o.fixed,
  }));
}

export function approvalPayload(edits: Partial<ReviewQuestion>) {
  return {
    content: edits.content,
    options: edits.options && approvalOptions(edits.options),
    pool_type: edits.pool_type ?? undefined,
    solution: edits.solution ?? undefined,
    difficulty: edits.difficulty,
    lesson_id: edits.lesson_id,
  };
}

export function useReviewQuestionCard(
  editedQuestion: ReviewQuestion,
  edits: Partial<ReviewQuestion>,
  onEdit: (changes: Partial<ReviewQuestion>) => void,
  onSuccess: (stillDraft: boolean) => void
) {
  const [submitting, setSubmitting] = useState(false);
  const [regenerating, setRegenerating] = useState(false);
  const [aiHint, setAiHint] = useState("");

  const approveMutation = useApproveQuestion();
  const rejectMutation = useRejectQuestion();
  const updateMutation = useUpdateQuestion();
  const regenerateMutation = useRegenerateSolution();

  const handleUpdateField = <K extends keyof ReviewQuestion>(field: K, value: ReviewQuestion[K]) => {
    onEdit({ [field]: value });
  };

  const handleUpdateOption = (oIdx: number, text: string) => {
    const options = [...editedQuestion.options];
    options[oIdx] = { ...options[oIdx], text };
    onEdit({ options });
  };

  const toggleOptionCorrectness = (oIdx: number) => {
    onEdit({
      options: editedQuestion.options.map((opt, idx) => ({ ...opt, is_correct: idx === oIdx })),
    });
  };

  const handleApprove = async () => {
    if (!editedQuestion.content.trim()) {
      toast.error("Nội dung câu hỏi không được để trống.");
      return;
    }
    if (editedQuestion.options.some((o) => !o.text.trim())) {
      toast.error("Vui lòng điền đủ nội dung các lựa chọn.");
      return;
    }
    if (!editedQuestion.options.some((o) => o.is_correct)) {
      toast.error("Cần có ít nhất một phương án đúng trước khi duyệt.");
      return;
    }

    setSubmitting(true);
    try {
      await approveMutation.mutateAsync({
        id: editedQuestion.id,
        payload: approvalPayload(edits),
      });
      toast.success("Đã duyệt và đưa câu hỏi vào ngân hàng.");
      onSuccess(false);
    } catch (err: unknown) {
      toast.error(getErrorMessage(err, "Lỗi khi phê duyệt câu hỏi"));
    } finally {
      setSubmitting(false);
    }
  };

  const handleSaveDraft = async () => {
    setSubmitting(true);
    try {
      await updateMutation.mutateAsync({
        id: editedQuestion.id,
        payload: {
          content: editedQuestion.content,
          options: approvalOptions(editedQuestion.options),
          solution: editedQuestion.solution ?? "",
          difficulty: (editedQuestion.difficulty as ReviewDifficulty) || "EASY",
          pool_type: editedQuestion.pool_type || "PRACTICE",
          lesson_id: editedQuestion.lesson_id,
        },
      });
      toast.success("Đã lưu chỉnh sửa nháp!");
      onSuccess(true);
    } catch (err: unknown) {
      toast.error(getErrorMessage(err, "Lỗi khi lưu câu hỏi nháp"));
    } finally {
      setSubmitting(false);
    }
  };

  const handleReject = async () => {
    if (!confirm("Bạn có chắc chắn muốn xóa/bỏ qua câu hỏi nháp này không?")) return;

    setSubmitting(true);
    try {
      await rejectMutation.mutateAsync(editedQuestion.id);
      toast.success("Đã xóa câu hỏi nháp.");
      onSuccess(false);
    } catch (err: unknown) {
      toast.error(getErrorMessage(err, "Lỗi khi xóa câu hỏi"));
    } finally {
      setSubmitting(false);
    }
  };

  const handleRegenerateSolution = async () => {
    setRegenerating(true);
    try {
      const res = await regenerateMutation.mutateAsync({
        id: editedQuestion.id,
        admin_hint: aiHint,
      });
      if (res && res.solution) {
        handleUpdateField("solution", res.solution);
        toast.success("Đã sinh lại lời giải mới bằng AI!");
      }
    } catch (err: unknown) {
      toast.error(getErrorMessage(err, "Lỗi khi sinh lại lời giải"));
    } finally {
      setRegenerating(false);
    }
  };

  return {
    editedQuestion,
    submitting,
    regenerating,
    aiHint,
    setAiHint,
    handleUpdateField,
    handleUpdateOption,
    toggleOptionCorrectness,
    handleApprove,
    handleSaveDraft,
    handleReject,
    handleRegenerateSolution,
  };
}
