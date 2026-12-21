"use client";

import { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import type { UseFormGetValues, UseFormSetValue } from "react-hook-form";
import { toast } from "sonner";

import { apiPatch, apiPut } from "@/lib/api";
import {
  useCreateLesson,
  useImportNotionLesson,
  useUpdateLesson,
} from "@/lib/queries";
import type {
  Lesson,
  LessonEditorInput,
  LessonEssayQuestionCreate,
  LessonVideoInput,
} from "../types";
import type { LessonEditorStep } from "../components/editor/lesson-editor-stepper";

interface UseLessonEditorActionsParams {
  initialData?: Lesson;
  videos: LessonVideoInput[];
  essayQuestions: LessonEssayQuestionCreate[];
  getValues: UseFormGetValues<LessonEditorInput>;
  setValue: UseFormSetValue<LessonEditorInput>;
  setCurrentStep: (step: LessonEditorStep) => void;
}

function getErrorMessage(err: unknown, fallback: string): string {
  if (err && typeof err === "object") {
    const maybe = err as {
      detail?: string;
      message?: string;
      response?: { data?: { detail?: string } };
    };
    return maybe.response?.data?.detail || maybe.detail || maybe.message || fallback;
  }
  return fallback;
}

export function useLessonEditorActions({
  initialData,
  videos,
  essayQuestions,
  getValues,
  setValue,
  setCurrentStep,
}: UseLessonEditorActionsParams) {
  const router = useRouter();
  const queryClient = useQueryClient();
  const isEdit = !!initialData;

  const createMut = useCreateLesson();
  const updateMut = useUpdateLesson(initialData?.id || "");
  const importNotionMut = useImportNotionLesson();

  const [isSaving, setIsSaving] = useState(false);
  // Track newly created lesson ID if a follow-up sync fails so retrying does not duplicate the lesson
  const createdLessonIdRef = useRef<string | null>(null);

  const handleBack = () => {
    router.push("/teacher/lessons");
  };

  const handleImportNotionZip = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    e.target.value = "";

    const formData = new FormData();
    formData.append("file", file);

    const currentModuleId = getValues("module_id");
    if (currentModuleId) {
      formData.append("module_id", currentModuleId);
    }

    if (isEdit && initialData?.id) {
      formData.append("lesson_id", initialData.id);
    }

    formData.append("name", "string");
    formData.append("description", "string");

    const loadingToast = toast.loading("Đang import bài giảng lý thuyết từ Notion...");
    try {
      const importedLesson = await importNotionMut.mutateAsync(formData);
      toast.dismiss(loadingToast);
      toast.success("Import bài học từ Notion thành công!");

      if (!isEdit) {
        router.push(`/teacher/lessons/${importedLesson.id}/edit?step=3`);
      } else {
        setValue("name", importedLesson.name, { shouldDirty: true, shouldValidate: true });
        setValue("description", importedLesson.description, {
          shouldDirty: true,
          shouldValidate: true,
        });
        setValue("content_md", importedLesson.content_md || "", {
          shouldDirty: true,
          shouldValidate: true,
        });
        if (importedLesson.slug) {
          setValue("slug", importedLesson.slug, { shouldDirty: true, shouldValidate: true });
        }
        if (importedLesson.module_id) {
          setValue("module_id", importedLesson.module_id, {
            shouldDirty: true,
            shouldValidate: true,
          });
        }
        setCurrentStep(3);
      }
    } catch (err: unknown) {
      toast.dismiss(loadingToast);
      console.error("Failed to import Notion zip", err);
      toast.error("Lỗi khi import file Notion: " + getErrorMessage(err, "Không rõ lỗi"));
    }
  };

  const onSubmit = async (values: LessonEditorInput) => {
    setIsSaving(true);
    try {
      const payload = {
        name: values.name,
        description: values.description || "",
        content_md: values.content_md || "",
        order: values.order,
        slug: values.slug || "",
        module_id: values.module_id || null,
      };

      let targetId = initialData?.id || createdLessonIdRef.current;
      if (isEdit) {
        const savedLesson = await updateMut.mutateAsync(payload);
        targetId = savedLesson?.id || initialData?.id || targetId;
      } else if (targetId) {
        await apiPatch(`/api/v1/lessons/${targetId}`, payload);
      } else {
        const savedLesson = await createMut.mutateAsync(payload);
        targetId = savedLesson?.id || null;
        createdLessonIdRef.current = targetId;
      }

      if (
        targetId &&
        (videos.length > 0 || (initialData?.videos && initialData.videos.length > 0))
      ) {
        try {
          await apiPut(`/api/v1/lessons/${targetId}/videos`, { videos });
        } catch (err: unknown) {
          console.error("Failed to sync lesson videos", err);
          toast.error(
            "Không thể lưu danh sách video tham khảo: " +
              getErrorMessage(err, "Vui lòng thử lại.")
          );
          return;
        }
      }

      const hadInitialEssays = (initialData?.essay_questions?.length || 0) > 0;
      if (targetId && (essayQuestions.length > 0 || hadInitialEssays)) {
        try {
          const normalizedEssays = essayQuestions.map((item, idx) => ({
            id: item.id ?? null,
            question_md: item.question_md.trim(),
            answer_md: item.answer_md.trim(),
            order: idx,
          }));
          await apiPut(`/api/v1/lessons/${targetId}/essay-questions`, {
            essay_questions: normalizedEssays,
          });
        } catch (err: unknown) {
          console.error("Failed to sync lesson essay questions", err);
          toast.error(
            "Không thể lưu câu hỏi tự luận: " + getErrorMessage(err, "Vui lòng thử lại.")
          );
          return;
        }
      }

      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["lessons"] }),
        queryClient.invalidateQueries({ queryKey: ["lessons", "by-slug"] }),
      ]);
      toast.success(isEdit ? "Cập nhật bài học thành công!" : "Tạo bài học thành công!");
      handleBack();
    } catch (err: unknown) {
      console.error("Failed to save lesson", err);
      toast.error("Không thể lưu bài học: " + getErrorMessage(err, "Vui lòng thử lại."));
    } finally {
      setIsSaving(false);
    }
  };

  return {
    isEdit,
    isSaving,
    isPendingMutation: isSaving || createMut.isPending || updateMut.isPending,
    isPendingImport: importNotionMut.isPending,
    handleBack,
    handleImportNotionZip,
    onSubmit,
  };
}
