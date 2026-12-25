"use client";

import { useState, useEffect, useCallback } from "react";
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

export function useReviewQuestionCard(
  question: ReviewQuestion,
  onSuccess: () => void
) {
  const [editedQuestion, setEditedQuestion] = useState<ReviewQuestion>(question);
  const [submitting, setSubmitting] = useState(false);
  const [regenerating, setRegenerating] = useState(false);
  const [aiHint, setAiHint] = useState("");

  const approveMutation = useApproveQuestion();
  const rejectMutation = useRejectQuestion();
  const updateMutation = useUpdateQuestion();
  const regenerateMutation = useRegenerateSolution();

  useEffect(() => {
    setEditedQuestion(question);
  }, [question]);

  const handleUpdateField = useCallback(
    <K extends keyof ReviewQuestion>(field: K, value: ReviewQuestion[K]) => {
      setEditedQuestion((prev) => ({
        ...prev,
        [field]: value,
      }));
    },
    []
  );

  const handleUpdateOption = useCallback(
    <K extends keyof QuestionOptionOut>(
      oIdx: number,
      field: K,
      value: QuestionOptionOut[K]
    ) => {
      setEditedQuestion((prev) => {
        const options = [...prev.options];
        options[oIdx] = { ...options[oIdx], [field]: value };
        return { ...prev, options };
      });
    },
    []
  );

  const toggleOptionCorrectness = useCallback((oIdx: number) => {
    setEditedQuestion((prev) => {
      const options = prev.options.map((opt, idx) => ({
        ...opt,
        is_correct: idx === oIdx,
      }));
      return { ...prev, options };
    });
  }, []);

  const options = editedQuestion.options.map((o) => ({
    id: o.id,
    text: o.text,
    is_correct: !!o.is_correct,
    fixed: !!o.fixed,
  }));

  const handleApprove = async () => {
    if (!editedQuestion.content.trim()) {
      toast.error("Nội dung câu hỏi không được để trống.");
      return;
    }
    if (options.some((o) => !o.text.trim())) {
      toast.error("Vui lòng điền đủ nội dung các lựa chọn.");
      return;
    }
    if (!options.some((o) => o.is_correct)) {
      toast.error("Cần có ít nhất một phương án đúng trước khi duyệt.");
      return;
    }

    setSubmitting(true);
    try {
      await approveMutation.mutateAsync({
        id: editedQuestion.id,
        payload: {
          content: editedQuestion.content === question.content ? undefined : editedQuestion.content,
          options: editedQuestion.options === question.options ? undefined : options,
          pool_type: editedQuestion.pool_type || "PRACTICE",
          solution: editedQuestion.solution ?? "",
          difficulty: editedQuestion.difficulty,
          lesson_id: editedQuestion.lesson_id,
        },
      });
      toast.success("Đã duyệt và đưa câu hỏi vào ngân hàng.");
      onSuccess();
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
          options,
          solution: editedQuestion.solution ?? "",
          difficulty: (editedQuestion.difficulty as ReviewDifficulty) || "EASY",
          pool_type: editedQuestion.pool_type || "PRACTICE",
          lesson_id: editedQuestion.lesson_id,
        },
      });
      toast.success("Đã lưu chỉnh sửa nháp!");
      onSuccess();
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
      onSuccess();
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
