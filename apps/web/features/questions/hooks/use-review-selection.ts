"use client";

import { useState } from "react";
import { toast } from "sonner";
import { getErrorMessage } from "@/lib/api";
import { useApproveQuestions, usePaginatedQuestions } from "../queries";
import { approvalPayload, type ReviewQuestion } from "./use-review-question-card";

const MAX_SELECTION = 100;

export function useReviewSelection(
  questions: ReviewQuestion[],
  filters: Parameters<typeof usePaginatedQuestions>[0],
  total: number,
) {
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [edits, setEdits] = useState<Record<string, Partial<ReviewQuestion>>>({});
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [confirming, setConfirming] = useState(false);
  const approval = useApproveQuestions();
  const all = usePaginatedQuestions({ ...filters, page: 1, page_size: MAX_SELECTION }, false);
  const allOnPage = questions.length > 0 && questions.every(q => selected.has(q.id));

  function clearSelection() {
    setSelected(new Set());
  }

  function resetSelection() {
    clearSelection();
    setEdits({});
    setErrors({});
    setConfirming(false);
  }

  async function selectAll() {
    const { data, isError } = await all.refetch();
    if (isError || !data || data.total !== total) {
      toast.error("Danh sách đã thay đổi hoặc chưa tải được. Hãy tải lại trang.");
      return;
    }
    setSelected(new Set(data.items.slice(0, MAX_SELECTION).map(q => q.id)));
  }

  function toggle(items: ReviewQuestion[]) {
    const next = new Set(selected);
    const remove = items.every(q => next.has(q.id));
    for (const q of items) {
      if (remove) next.delete(q.id);
      else next.add(q.id);
    }
    if (next.size > MAX_SELECTION) {
      toast.error(`Mỗi lần duyệt tối đa ${MAX_SELECTION} câu hỏi.`);
      return;
    }
    setSelected(next);
  }

  function edit(id: string, changes: Partial<ReviewQuestion>) {
    setEdits(previous => ({ ...previous, [id]: { ...previous[id], ...changes } }));
    setErrors(previous => ({ ...previous, [id]: "" }));
  }

  function clearEdits(ids: string[]) {
    setErrors(previous => {
      const next = { ...previous };
      ids.forEach(id => delete next[id]);
      return next;
    });
    setEdits(previous => {
      const next = { ...previous };
      ids.forEach(id => delete next[id]);
      return next;
    });
  }

  function finishCard(id: string, stillDraft: boolean) {
    clearEdits([id]);
    if (!stillDraft) {
      setSelected(previous => {
        const next = new Set(previous);
        next.delete(id);
        return next;
      });
    }
  }

  async function approve() {
    if (!selected.size || approval.isPending) return;
    const items = Array.from(selected, id => ({
      question_id: id,
      ...approvalPayload(edits[id] ?? {}),
    }));
    try {
      const results = await approval.mutateAsync(items);
      const approved = results.filter(r => r.ok).map(r => r.question_id);
      const failed = results.filter(r => !r.ok);
      clearEdits(approved);
      setSelected(new Set(failed.map(r => r.question_id)));
      setErrors(Object.fromEntries(failed.map(r => [r.question_id, r.error ?? "Chưa duyệt được câu hỏi."])));
      if (failed.length) {
        toast.warning(`Đã duyệt ${approved.length} câu. ${failed.length} câu cần kiểm tra lại.`);
      } else {
        toast.success(`Đã đưa ${approved.length} câu vào Ngân hàng câu hỏi.`);
      }
    } catch (err) {
      toast.error(getErrorMessage(err, "Không thể duyệt các câu đã chọn."));
    } finally {
      setConfirming(false);
    }
  }

  return {
    selected, edits, errors, allOnPage, toggle, edit, clearSelection, resetSelection,
    finishCard, confirming, setConfirming, approve, pending: approval.isPending,
    selectAll, canSelectAll: total > questions.length && selected.size < Math.min(total, MAX_SELECTION),
    maxSelection: MAX_SELECTION,
    selecting: all.isFetching,
  };
}
