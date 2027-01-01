import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiGet, apiPost, apiPatch, apiClient } from "@/lib/api";
import { z } from "zod";
import {
  QuestionOutSchema,
  PaginatedQuestionsOutSchema,
  PDFParseResponseSchema,
  TagOutSchema,
  type QuestionCreate,
  type QuestionOut,
  type PaginatedQuestionsOut,
  type PDFParseResponse,
  type TagOut,
} from "./types";
import { RelativeDocumentSchema, type RelativeDocument } from "@/lib/types";

export function useQuestions(params?: {
  pool_type?: string;
  tag?: string;
  lesson_id?: string;
  import_session_id?: string;
  status?: string;
  difficulty?: string;
  related_questions?: boolean;
  search?: string;
  page?: number;
  page_size?: number;
  offset?: number;
  limit?: number;
}) {
  const search = new URLSearchParams();
  if (params?.pool_type) search.set("pool_type", params.pool_type);
  if (params?.tag) search.set("tag", params.tag);
  if (params?.lesson_id) search.set("lesson_id", params.lesson_id);
  if (params?.import_session_id) search.set("import_session_id", params.import_session_id);
  if (params?.status) search.set("status", params.status);
  if (params?.difficulty) search.set("difficulty", params.difficulty);
  if (params?.related_questions !== undefined) search.set("related_questions", String(params.related_questions));
  if (params?.search) search.set("search", params.search);
  if (params?.page !== undefined) search.set("page", String(params.page));
  if (params?.page_size !== undefined) search.set("page_size", String(params.page_size));
  if (params?.offset !== undefined) search.set("offset", String(params.offset));
  if (params?.limit) search.set("limit", String(params.limit));

  const qs = search.toString() ? `?${search.toString()}` : "";

  return useQuery({
    queryKey: ["questions", params],
    queryFn: () => apiGet<QuestionOut[]>(`/api/v1/questions${qs}`, z.array(QuestionOutSchema)),
    staleTime: 30_000,
  });
}

export function usePaginatedQuestions(params?: {
  pool_type?: string;
  tag?: string;
  lesson_id?: string;
  import_session_id?: string;
  status?: string;
  difficulty?: string;
  related_questions?: boolean;
  search?: string;
  page?: number;
  page_size?: number;
}, enabled = true) {
  const search = new URLSearchParams();
  search.set("paginated", "true");
  if (params?.pool_type) search.set("pool_type", params.pool_type);
  if (params?.tag) search.set("tag", params.tag);
  if (params?.lesson_id) search.set("lesson_id", params.lesson_id);
  if (params?.import_session_id) search.set("import_session_id", params.import_session_id);
  if (params?.status) search.set("status", params.status);
  if (params?.difficulty) search.set("difficulty", params.difficulty);
  if (params?.related_questions !== undefined) search.set("related_questions", String(params.related_questions));
  if (params?.search) search.set("search", params.search);
  if (params?.page !== undefined) search.set("page", String(params.page));
  if (params?.page_size !== undefined) search.set("page_size", String(params.page_size));

  const qs = `?${search.toString()}`;

  return useQuery({
    queryKey: ["questions", "paginated", params],
    enabled,
    queryFn: () => apiGet<PaginatedQuestionsOut>(`/api/v1/questions${qs}`, PaginatedQuestionsOutSchema),
    staleTime: 30_000,
  });
}

export function useCreateQuestion() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: QuestionCreate) =>
      apiPost<QuestionOut>("/api/v1/questions", body, QuestionOutSchema),
    onSuccess: (createdQuestion) => {
      void qc.invalidateQueries({ queryKey: ["questions"] });
      if (createdQuestion?.id) {
        qc.setQueryData(["question", createdQuestion.id], createdQuestion);
      }
    },
  });
}

export function useUpdateQuestion() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: Partial<QuestionCreate> }) =>
      apiPatch<QuestionOut>(`/api/v1/questions/${id}`, payload, QuestionOutSchema),
    onSuccess: (updatedQuestion, variables) => {
      void qc.invalidateQueries({ queryKey: ["questions"] });
      void qc.invalidateQueries({ queryKey: ["question", variables.id] });
      void qc.invalidateQueries({ queryKey: ["question"] });
      if (updatedQuestion) {
        qc.setQueryData(["question", variables.id], updatedQuestion);
      }
    },
  });
}

export function useDeleteQuestion() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) =>
      apiClient.delete(`/api/v1/questions/${id}`).then((r) => r.data),
    onSuccess: (_data, id) => {
      void qc.invalidateQueries({ queryKey: ["questions"] });
      void qc.invalidateQueries({ queryKey: ["question", id] });
      void qc.invalidateQueries({ queryKey: ["question"] });
    },
  });
}

export function useBulkDeleteQuestions() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (questionIds: string[]) =>
      apiPost<{ deleted_count: number }>("/api/v1/questions/bulk-delete", {
        question_ids: questionIds,
      }),
    onSuccess: (_data, questionIds) => {
      void qc.invalidateQueries({ queryKey: ["questions"] });
      questionIds.forEach((id) => {
        void qc.invalidateQueries({ queryKey: ["question", id] });
      });
      void qc.invalidateQueries({ queryKey: ["question"] });
    },
  });
}

export function useBulkCreateQuestions() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: {
      questions: {
        question: string;
        options: { text: string; is_correct?: boolean; fixed?: boolean }[];
        solution?: string;
        pool_type?: string;
      }[];
      lesson_id?: string;
      pool_type?: string;
      tags?: string[];
    }) =>
      apiPost<QuestionOut[]>("/api/v1/questions/bulk", body, z.array(QuestionOutSchema)),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["questions"] });
    },
  });
}

export function useParsePDF() {
  return useMutation({
    mutationFn: async (formData: FormData) => {
      const res = await apiClient.post<PDFParseResponse>(
        "/api/v1/questions/parse-pdf",
        formData,
        PDFParseResponseSchema
      );
      return res.data;
    },
  });
}

export function useImportPDF() {
  return useMutation({
    mutationFn: async (formData: FormData) => {
      const res = await apiClient.post<{ job_id: string; status: string; message: string }>(
        "/api/v1/pdf-import/import-pdf",
        formData
      );
      return res.data;
    },
  });
}

export function useUploadPDF() {
  return useMutation({
    mutationFn: async (args: FormData | { formData: FormData; hasPassword?: boolean }) => {
      const formData = args instanceof FormData ? args : args.formData;
      const hasPassword = args instanceof FormData ? false : !!args.hasPassword;
      const path = hasPassword ? "/api/v1/pdf-import/upload-with-password" : "/api/v1/pdf-import/upload";

      const res = await apiClient.post<{ ok: boolean; job_id?: string; status?: string; error?: string; is_encrypted?: boolean }>(
        path,
        formData
      );
      return res.data;
    },
  });
}

export function usePresignUpload() {
  return useMutation({
    mutationFn: ({
      key,
      content_type,
    }: {
      key: string;
      content_type: string;
    }) =>
      apiPost<{ presigned_url: string; key: string; public_url: string }>(
        "/api/v1/uploads/presign",
        { key, content_type },
        z.object({
          presigned_url: z.string(),
          key: z.string(),
          public_url: z.string(),
        })
      ),
  });
}

export function useTags() {
  return useQuery({
    queryKey: ["tags"],
    queryFn: () => apiGet<TagOut[]>("/api/v1/tags", z.array(TagOutSchema)),
    staleTime: 5 * 60_000,
  });
}

export function useCreateTag() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: { name: string }) =>
      apiPost<TagOut>("/api/v1/tags", body, TagOutSchema),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["tags"] });
    },
  });
}

export function useDeleteTag() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) =>
      apiClient.delete(`/api/v1/tags/${id}`).then((r) => r.data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["tags"] });
    },
  });
}

export function useQuestion(id: string) {
  return useQuery({
    queryKey: ["question", id],
    queryFn: () => apiGet<QuestionOut>(`/api/v1/questions/${id}`, QuestionOutSchema),
    enabled: !!id,
  });
}

export function useRelativeDocuments(questionId: string) {
  return useQuery({
    queryKey: ["questions", questionId, "relative-documents"],
    queryFn: () =>
      apiGet<RelativeDocument[]>(
        `/api/v1/questions/${questionId}/relative-documents?limit=3`,
        z.array(RelativeDocumentSchema)
      ),
    enabled: !!questionId,
    staleTime: 30_000,
  });
}

export function useImportSessionStatus(jobId: string, enabled: boolean = false) {
  return useQuery({
    queryKey: ["pdf-import", "status", jobId],
    queryFn: () =>
      apiGet<{
        job_id: string;
        status: "PROCESSING" | "COMPLETED" | "FAILED";
        total_questions: number;
        processed_questions: number;
        error_message: string | null;
        file_name: string;
        created_at: string;
      }>(`/api/v1/pdf-import/${jobId}/status`),
    enabled: !!jobId && enabled,
    refetchInterval: (query) => {
      const data = query.state.data;
      if (data?.status === "COMPLETED" || data?.status === "FAILED") {
        return false;
      }
      return 2000;
    },
  });
}

export function useDraftQuestions(jobId: string) {
  return useQuery({
    queryKey: ["pdf-import", "questions", jobId],
    queryFn: () =>
      apiGet<{
        questions: QuestionOut[];
        total: number;
      }>(`/api/v1/pdf-import/${jobId}/questions`),
    enabled: !!jobId,
  });
}

type ApprovalPayload = {
  content?: string;
  solution?: string;
  difficulty?: string;
  lesson_id?: string | null;
  pool_type?: string;
  options?: { id: string; text: string; is_correct: boolean; fixed: boolean }[];
};

type ApprovalResult = {
  ok: boolean;
  question_id: string;
  status: string | null;
  error: string | null;
};

export function useApproveQuestions() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (questions: (ApprovalPayload & { question_id: string })[]) =>
      apiPost<ApprovalResult[]>("/api/v1/pdf-import/questions/approve-bulk", { questions }),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["questions"] });
      void qc.invalidateQueries({ queryKey: ["pdf-import", "questions"] });
    },
  });
}

export function useApproveQuestion() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async ({
      id,
      payload,
    }: {
      id: string;
      payload: ApprovalPayload;
    }) => {
      return apiPatch<ApprovalResult>(
        `/api/v1/pdf-import/questions/${id}/approve`,
        payload
      );
    },
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["questions"] });
      void qc.invalidateQueries({ queryKey: ["pdf-import", "questions"] });
    },
  });
}

export function useRejectQuestion() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) => {
      const res = await apiClient.delete<{ ok: boolean; question_id: string; deleted: boolean }>(
        `/api/v1/pdf-import/questions/${id}`
      );
      return res.data;
    },
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["questions"] });
      void qc.invalidateQueries({ queryKey: ["pdf-import", "questions"] });
    },
  });
}

export function useRegenerateSolution() {
  return useMutation({
    mutationFn: async ({ id, admin_hint }: { id: string; admin_hint?: string }) => {
      return apiPost<{ ok: boolean; question_id: string; solution: string }>(
        `/api/v1/pdf-import/questions/${id}/regenerate-solution`,
        { admin_hint: admin_hint || "" }
      );
    },
  });
}

export function useCheckRelatedQuestions(params: {
  content: string;
  pool_type?: string;
  enabled?: boolean;
}) {
  return useQuery({
    queryKey: ["questions", "related-live", params.content, params.pool_type],
    queryFn: () => {
      return apiPost<
        (QuestionOut & { score?: number; similarity?: number; distance?: number })[]
      >("/api/v1/questions/related", {
        content: params.content,
        pool_type: params.pool_type || "PRACTICE",
        limit: 5,
        min_score: 0.7,
      });
    },
    enabled: !!params.enabled && params.content.trim().length >= 5,
    retry: false,
    staleTime: 30_000,
  });
}


