"use client";

import { useCallback, useEffect, useState } from "react";
import type {
  FieldArrayWithId,
  UseFieldArrayUpdate,
  UseFormGetValues,
  UseFormSetValue,
} from "react-hook-form";
import { usePresignUpload } from "@/lib/queries";
import { uploadImage } from "@/lib/upload-utils";
import type { QuestionFormValues } from "../types";

function getTextareaElement(target: "content" | "solution" | string) {
  const id =
    target === "content"
      ? "editor-content"
      : target === "solution"
      ? "editor-solution"
      : `editor-option-${target}`;
  return document.getElementById(id) as HTMLTextAreaElement | null;
}

function resizeTextareaKeepingScroll(textarea: HTMLTextAreaElement | null) {
  if (!textarea) return;
  const parent = textarea.closest(".overflow-y-auto");
  const scrollTop = parent ? parent.scrollTop : 0;
  textarea.style.height = "auto";
  textarea.style.height = `${textarea.scrollHeight}px`;
  if (parent) {
    parent.scrollTop = scrollTop;
  }
}

interface UseQuestionEditorTextareaParams {
  fields: FieldArrayWithId<QuestionFormValues, "options", "id">[];
  update: UseFieldArrayUpdate<QuestionFormValues, "options">;
  setValue: UseFormSetValue<QuestionFormValues>;
  getValues: UseFormGetValues<QuestionFormValues>;
  watchContent: string;
  watchSolution?: string;
  watchOptions: QuestionFormValues["options"];
  currentStep: 1 | 2 | 3;
}

export function useQuestionEditorTextarea({
  fields,
  update,
  setValue,
  getValues,
  watchContent,
  watchSolution,
  watchOptions,
  currentStep,
}: UseQuestionEditorTextareaParams) {
  const presign = usePresignUpload();
  const [uploading, setUploading] = useState<string | null>(null);

  const applyFieldValue = useCallback(
    (target: "content" | "solution" | string, newValue: string) => {
      if (target === "content") {
        setValue("content", newValue, { shouldDirty: true, shouldValidate: true });
      } else if (target === "solution") {
        setValue("solution", newValue, { shouldDirty: true, shouldValidate: true });
      } else {
        const idx = fields.findIndex((f) => f.id === target);
        if (idx !== -1) {
          update(idx, { ...fields[idx], text: newValue });
        }
      }
    },
    [fields, setValue, update]
  );

  const handleUpload = useCallback(
    async (file: File, target: "content" | "solution" | string) => {
      setUploading(target);
      const textarea = getTextareaElement(target);

      try {
        const url = await uploadImage(file, presign.mutateAsync);
        const markdown = `\n![image](${url})\n`;

        if (textarea) {
          const start = textarea.selectionStart ?? textarea.value.length;
          const end = textarea.selectionEnd ?? textarea.value.length;
          const currentText = textarea.value;
          const newValue =
            currentText.substring(0, start) + markdown + currentText.substring(end);

          applyFieldValue(target, newValue);

          setTimeout(() => {
            textarea.focus();
            textarea.setSelectionRange(start + markdown.length, start + markdown.length);
          }, 10);
        } else {
          if (target === "content") {
            applyFieldValue("content", (getValues("content") ?? "") + markdown);
          } else if (target === "solution") {
            applyFieldValue("solution", (getValues("solution") ?? "") + markdown);
          } else {
            const idx = fields.findIndex((f) => f.id === target);
            if (idx !== -1) {
              const currentText = getValues(`options.${idx}.text`) ?? "";
              applyFieldValue(target, currentText + markdown);
            }
          }
        }
      } catch (err) {
        console.error("Upload failed", err);
      } finally {
        setUploading(null);
      }
    },
    [applyFieldValue, fields, getValues, presign.mutateAsync]
  );

  const insertFormat = useCallback(
    (field: "content" | "solution" | string, before: string, after = "") => {
      const textarea = getTextareaElement(field);
      if (!textarea) return;

      const start = textarea.selectionStart;
      const end = textarea.selectionEnd;
      const text = textarea.value;
      const selected = text.substring(start, end);
      const replacement = before + selected + after;
      const newValue = text.substring(0, start) + replacement + text.substring(end);

      applyFieldValue(field, newValue);

      setTimeout(() => {
        textarea.focus();
        textarea.setSelectionRange(
          start + before.length,
          start + before.length + selected.length
        );
      }, 10);
    },
    [applyFieldValue]
  );

  const handleInsertLink = useCallback(
    (field: "content" | "solution" | string) => {
      const textarea = getTextareaElement(field);
      if (!textarea) return;

      const start = textarea.selectionStart;
      const end = textarea.selectionEnd;
      const text = textarea.value;
      const selected = text.substring(start, end).trim();

      let replacement = "";
      if (selected.startsWith("http://") || selected.startsWith("https://")) {
        const title = prompt("Nhập tiêu đề hiển thị cho liên kết này (hoặc để trống):");
        if (title === null) return;
        replacement = `[${title.trim() || selected}](${selected})`;
      } else {
        const url = prompt(
          selected
            ? `Nhập địa chỉ URL cho liên kết '${selected}':`
            : "Nhập địa chỉ URL của liên kết:",
          "https://"
        );
        if (url === null) return;
        replacement = `[${selected || "Link"}](${url.trim() || "url"})`;
      }

      const newValue = text.substring(0, start) + replacement + text.substring(end);
      applyFieldValue(field, newValue);

      setTimeout(() => {
        textarea.focus();
        textarea.setSelectionRange(start, start + replacement.length);
      }, 10);
    },
    [applyFieldValue]
  );

  useEffect(() => {
    resizeTextareaKeepingScroll(getTextareaElement("content"));
  }, [watchContent, currentStep]);

  useEffect(() => {
    resizeTextareaKeepingScroll(getTextareaElement("solution"));
  }, [watchSolution, currentStep]);

  useEffect(() => {
    if (fields.length === 0) return;
    const firstTextarea = getTextareaElement(fields[0].id);
    const parent = firstTextarea?.closest(".overflow-y-auto");
    const scrollTop = parent ? parent.scrollTop : 0;

    fields.forEach((field) => {
      const textarea = getTextareaElement(field.id);
      if (textarea) {
        textarea.style.height = "auto";
        textarea.style.height = `${textarea.scrollHeight}px`;
      }
    });

    if (parent) {
      parent.scrollTop = scrollTop;
    }
  }, [watchOptions, currentStep, fields]);

  return {
    uploading,
    handleUpload,
    insertFormat,
    handleInsertLink,
  };
}
