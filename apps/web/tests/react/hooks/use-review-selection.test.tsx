import { act, renderHook } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { useReviewSelection } from "@/features/questions/hooks/use-review-selection";
import type { ReviewQuestion } from "@/features/questions/hooks/use-review-question-card";

const { approve, refetch } = vi.hoisted(() => ({ approve: vi.fn(), refetch: vi.fn() }));
vi.mock("@/features/questions/queries", () => ({
  useApproveQuestions: () => ({ mutateAsync: approve, isPending: false }),
  usePaginatedQuestions: () => ({ refetch, isFetching: false }),
}));
vi.mock("@/lib/queries", () => ({}));
vi.mock("sonner", () => ({ toast: { warning: vi.fn(), error: vi.fn() } }));

const questions: ReviewQuestion[] = Array.from({ length: 120 }, (_, index) => ({
  id: String(index), content: "Câu hỏi", options: [], tags: [], created_by: 1,
}));

describe("useReviewSelection", () => {
  it("chọn 100 câu đầu khi danh sách dài hơn giới hạn", async () => {
    refetch.mockResolvedValue({ data: { total: questions.length, items: questions } });
    const { result } = renderHook(() => useReviewSelection(questions.slice(0, 10), {}, questions.length));
    expect(result.current.canSelectAll).toBe(true);
    await act(async () => { await result.current.selectAll(); });
    expect(Array.from(result.current.selected)).toEqual(questions.slice(0, 100).map(q => q.id));
  });

  it("giữ câu lỗi và bản sửa đến khi đổi bộ lọc", async () => {
    const page = questions.slice(0, 2);
    approve.mockResolvedValue([
      { question_id: "0", ok: true },
      { question_id: "1", ok: false, error: "Thiếu đáp án" },
    ]);
    const { result } = renderHook(() => useReviewSelection(page, {}, page.length));
    act(() => {
      result.current.toggle(page);
      result.current.edit("0", { content: "Đã duyệt" });
      result.current.edit("1", { content: "Cần sửa" });
    });
    await act(async () => { await result.current.approve(); });
    expect(Array.from(result.current.selected)).toEqual(["1"]);
    expect(result.current.edits).toEqual({ "1": { content: "Cần sửa" } });
    expect(result.current.errors).toEqual({ "1": "Thiếu đáp án" });
    act(() => result.current.resetSelection());
    expect(result.current.selected.size).toBe(0);
    expect(result.current.edits).toEqual({});
    expect(result.current.errors).toEqual({});
  });
});
