import {
  useQuery,
  useMutation,
  useQueryClient,
  type UseQueryOptions,
} from "@tanstack/react-query";
import { apiGet, apiPost, apiPatch, apiPut, apiClient } from "@/lib/api";
import {
  LessonSchema,
  ModuleSchema,
  LessonVideoSchema,
  type Lesson,
  type Module,
  type LessonVideo,
  type LessonVideoInput,
  type LessonEssayQuestion,
  type LessonEssayQuestionCreate,
} from "./types";
import { z } from "zod";

type ExtraQueryOptions<TData> = Omit<
  UseQueryOptions<TData, Error, TData>,
  "queryKey" | "queryFn"
>;

export function useLessons(options?: ExtraQueryOptions<Lesson[]>) {
  return useQuery<Lesson[]>({
    queryKey: ["lessons"],
    queryFn: () => apiGet<Lesson[]>("/api/v1/lessons", z.array(LessonSchema)),
    staleTime: 60_000,
    ...options,
  });
}

export function useLesson(id: string, options?: ExtraQueryOptions<Lesson>) {
  return useQuery<Lesson>({
    queryKey: ["lessons", id],
    queryFn: () => apiGet<Lesson>(`/api/v1/lessons/${id}`),
    staleTime: 60_000,
    enabled: !!id,
    ...options,
  });
}

export function useCreateLesson() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: {
      name: string;
      description?: string;
      content_md?: string;
      order?: number;
      slug?: string;
      module_id?: string | null;
    }) => apiPost<Lesson>("/api/v1/lessons", body, LessonSchema),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["lessons"] }),
  });
}

export function useUpdateLesson(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: {
      name?: string;
      description?: string;
      content_md?: string;
      order?: number;
      slug?: string;
      module_id?: string | null;
    }) => apiPatch<Lesson>(`/api/v1/lessons/${id}`, body, LessonSchema),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["lessons"] }),
  });
}

export function useUpdateLessonVideos(lessonId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (videos: LessonVideoInput[]) =>
      apiPut<LessonVideo[]>(
        `/api/v1/lessons/${lessonId}/videos`,
        { videos },
        z.array(LessonVideoSchema)
      ),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["lessons"] });
      void qc.invalidateQueries({ queryKey: ["lessons", "by-slug"] });
    },
  });
}

export interface DeleteLessonParams {
  id: string;
  action?: "reassign" | "unassign" | "delete";
  reassign_to_lesson_id?: string;
}

export function useDeleteLesson() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (params: string | DeleteLessonParams) => {
      const id = typeof params === "string" ? params : params.id;
      const queryParams = new URLSearchParams();
      if (typeof params !== "string") {
        if (params.action) queryParams.set("action", params.action);
        if (params.reassign_to_lesson_id) {
          queryParams.set("reassign_to_lesson_id", params.reassign_to_lesson_id);
        }
      }
      const qs = queryParams.toString();
      const url = `/api/v1/lessons/${id}${qs ? `?${qs}` : ""}`;
      return apiClient.delete(url).then((r) => r.data);
    },
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["lessons"] });
      void qc.invalidateQueries({ queryKey: ["questions"] });
    },
  });
}

export function useLessonBySlug(
  slug: string,
  options?: ExtraQueryOptions<Lesson>
) {
  return useQuery<Lesson>({
    queryKey: ["lessons", "by-slug", slug],
    queryFn: () => apiGet<Lesson>(`/api/v1/lessons/by-slug/${slug}`),
    staleTime: 60_000,
    enabled: !!slug,
    ...options,
  });
}

export function useLessonEssayQuestions(
  lessonId: string,
  options?: ExtraQueryOptions<LessonEssayQuestion[]>
) {
  return useQuery<LessonEssayQuestion[]>({
    queryKey: ["lessons", lessonId, "essay-questions"],
    queryFn: () =>
      apiGet<LessonEssayQuestion[]>(
        `/api/v1/lessons/${lessonId}/essay-questions`
      ),
    staleTime: 60_000,
    enabled: !!lessonId,
    ...options,
  });
}

export function useSyncLessonEssayQuestions(lessonId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (essayQuestions: LessonEssayQuestionCreate[]) =>
      apiPut<LessonEssayQuestion[]>(
        `/api/v1/lessons/${lessonId}/essay-questions`,
        { essay_questions: essayQuestions }
      ),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["lessons"] });
      void qc.invalidateQueries({ queryKey: ["lessons", lessonId] });
      void qc.invalidateQueries({ queryKey: ["lessons", "by-slug"] });
    },
  });
}

export function useModules(options?: ExtraQueryOptions<Module[]>) {
  return useQuery<Module[]>({
    queryKey: ["modules"],
    queryFn: () => apiGet<Module[]>("/api/v1/modules", z.array(ModuleSchema)),
    staleTime: 60_000,
    ...options,
  });
}

export function useCreateModule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: { name: string; description?: string; order?: number }) =>
      apiPost<Module>("/api/v1/modules", body, ModuleSchema),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["modules"] }),
  });
}

export function useUpdateModule(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: { name?: string; description?: string; order?: number }) =>
      apiPatch<Module>(`/api/v1/modules/${id}`, body, ModuleSchema),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["modules"] }),
  });
}

export function useDeleteModule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) =>
      apiClient.delete(`/api/v1/modules/${id}`).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["modules"] }),
  });
}

export function useReorderModules() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: { module_ids: string[] }) =>
      apiClient.post("/api/v1/modules/reorder", body).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["modules"] }),
  });
}

export function useReorderLessons() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: {
      items: { id: string; order: number; module_id: string | null }[];
    }) => apiClient.post("/api/v1/lessons/reorder", body).then((r) => r.data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["lessons"] });
      qc.invalidateQueries({ queryKey: ["modules"] });
    },
  });
}

export function useImportNotionLesson() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: FormData) =>
      apiClient
        .post<Lesson>("/api/v1/lessons/import-notion", body)
        .then((r) => r.data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["lessons"] });
      qc.invalidateQueries({ queryKey: ["modules"] });
    },
  });
}
