"use client";

import React, { useMemo, useState } from "react";
import { useForm, useFieldArray, FormProvider } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { motion } from "framer-motion";
import { SplitPaneHandle } from "@/components/ui/split-pane-handle";
import { useSplitPane } from "@/hooks/use-split-pane";
import { useCreateQuestion, useUpdateQuestion, useTags } from "@/lib/queries";
import type { QuestionOut } from "@/lib/types";
import { QuestionFormSchema, type QuestionFormValues } from "@/features/questions/types";
import { useQuestionEditorTextarea } from "../hooks/use-question-editor-textarea";
import { EditorHeader, type QuestionEditorViewMode } from "./editor/editor-header";
import {
  EditorFooter,
  EditorStepper,
  type QuestionEditorStep,
} from "./editor/editor-stepper";
import { EditorStep1 } from "./editor/editor-step1";
import { EditorStep2 } from "./editor/editor-step2";
import { EditorStep3 } from "./editor/editor-step3";
import { EditorPreview } from "./editor/editor-preview";

interface Props {
  lessonId: string;
  initialData?: QuestionOut;
  onClose: () => void;
  onSuccess: () => void;
}

const newOption = () => ({
  id: crypto.randomUUID().split("-")[0],
  text: "",
  is_correct: false,
});

function buildDefaultOptions(initialData?: QuestionOut) {
  if (initialData?.options?.length) {
    return initialData.options.map((o) => ({
      id: o.id ?? newOption().id,
      text: o.text,
      is_correct: o.is_correct,
    }));
  }
  return [
    { ...newOption(), is_correct: true },
    newOption(),
    newOption(),
    newOption(),
  ];
}

export default function QuestionEditorModal({
  lessonId,
  initialData,
  onClose,
  onSuccess,
}: Props) {
  const createMut = useCreateQuestion();
  const updateMut = useUpdateQuestion();
  const { data: allTags = [] } = useTags();

  const [viewMode, setViewMode] = useState<QuestionEditorViewMode>("split");
  const [currentStep, setCurrentStep] = useState<QuestionEditorStep>(1);

  const { containerRef, editorWidth, isDragging, isDesktop, startResize } = useSplitPane({
    initialWidth: 60,
    minWidth: 20,
    maxWidth: 80,
  });

  const methods = useForm<QuestionFormValues>({
    resolver: zodResolver(QuestionFormSchema),
    defaultValues: {
      pool_type: initialData?.pool_type ?? "PRACTICE",
      difficulty:
        (initialData?.difficulty as QuestionFormValues["difficulty"]) ?? "EASY",
      content: initialData?.content ?? "",
      options: buildDefaultOptions(initialData),
      solution: initialData?.solution ?? "",
      lesson_id: initialData?.lesson_id || lessonId,
      tags: [],
    },
  });

  const {
    control,
    handleSubmit,
    watch,
    setValue,
    getValues,
    trigger,
    formState: { isSubmitting },
  } = methods;

  React.useEffect(() => {
    if (!initialData) return;
    const tagIds =
      initialData.tags && allTags.length
        ? allTags
            .filter((tag) => initialData.tags.includes(tag.name))
            .map((tag) => tag.id)
        : [];

    methods.reset({
      pool_type: initialData.pool_type ?? "PRACTICE",
      difficulty:
        (initialData.difficulty as QuestionFormValues["difficulty"]) ?? "EASY",
      content: initialData.content ?? "",
      options: buildDefaultOptions(initialData),
      solution: initialData.solution ?? "",
      lesson_id: initialData.lesson_id || lessonId,
      tags: tagIds,
    });
  }, [initialData, allTags, lessonId, methods]);

  const { fields, append, remove, update } = useFieldArray({
    control,
    name: "options",
  });

  const watchContent = watch("content");
  const watchOptions = watch("options");
  const watchSolution = watch("solution");

  const { uploading, handleUpload, insertFormat, handleInsertLink } =
    useQuestionEditorTextarea({
      fields,
      update,
      setValue,
      getValues,
      watchContent,
      watchSolution,
      watchOptions,
      currentStep,
    });

  const handleSelectStep = async (targetStep: QuestionEditorStep) => {
    if (targetStep === 1) {
      setCurrentStep(1);
      return;
    }
    if (targetStep === 2) {
      const isContentValid = await trigger("content");
      if (isContentValid) setCurrentStep(2);
      return;
    }
    const isContentValid = await trigger("content");
    const isOptionsValid = await trigger("options");
    if (isContentValid && isOptionsValid) setCurrentStep(3);
  };

  const handleNextStep = async (e?: React.MouseEvent) => {
    if (e) {
      e.preventDefault();
      e.stopPropagation();
    }
    if (currentStep === 1) {
      const isValid = await trigger("content");
      if (isValid) setCurrentStep(2);
    } else if (currentStep === 2) {
      const isValid = await trigger("options");
      if (isValid) setCurrentStep(3);
    }
  };

  const handlePrevStep = () => {
    if (currentStep > 1) {
      setCurrentStep((prev) => (prev - 1) as QuestionEditorStep);
    }
  };

  const onSubmit = async (values: QuestionFormValues) => {
    try {
      const payload = {
        pool_type: values.pool_type,
        difficulty: values.difficulty,
        content: values.content,
        options: values.options,
        solution: values.solution || undefined,
        tags: values.tags || [],
        lesson_id: values.lesson_id || lessonId,
      };
      if (initialData) {
        await updateMut.mutateAsync({ id: initialData.id, payload });
      } else {
        await createMut.mutateAsync(payload);
      }
      onSuccess();
      onClose();
    } catch (err) {
      console.error("Save failed", err);
    }
  };

  const previewOptions = useMemo(
    () =>
      watchOptions?.map((opt, i) => ({
        id: opt.id,
        text:
          opt.text?.trim() ||
          `*(Chưa nhập đáp án ${String.fromCharCode(65 + i)})*`,
        is_correct: opt.is_correct,
      })) ?? [],
    [watchOptions]
  );

  const isPending = createMut.isPending || updateMut.isPending || isSubmitting;

  return (
    <FormProvider {...methods}>
      <motion.div
        key="question-editor-modal"
        initial={{ opacity: 0, y: 15 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: 15 }}
        transition={{ duration: 0.22, ease: "easeOut" }}
        className={`fixed inset-0 z-[110] bg-white dark:bg-navy-blue flex flex-col w-screen h-screen overflow-hidden text-left ${
          isDragging ? "select-none cursor-col-resize" : ""
        }`}
      >
        <EditorHeader
          isEdit={!!initialData}
          control={control}
          viewMode={viewMode}
          onChangeViewMode={setViewMode}
          onClose={onClose}
        />

        <div
          ref={containerRef}
          className="flex-1 flex flex-col lg:flex-row overflow-hidden relative"
        >
          <form
            id="question-form"
            onSubmit={handleSubmit(onSubmit)}
            className={`flex-1 flex flex-col overflow-y-auto custom-scrollbar ${
              viewMode === "preview" ? "hidden" : ""
            }`}
            style={
              viewMode === "split" && isDesktop
                ? { width: `${editorWidth}%`, flex: "none" }
                : undefined
            }
          >
            <div className="flex-1 px-4 md:px-6 py-6 w-full flex flex-col">
              <EditorStepper
                currentStep={currentStep}
                onSelectStep={handleSelectStep}
              />

              <div className="flex-1">
                {currentStep === 1 && (
                  <EditorStep1
                    insertFormat={insertFormat}
                    onInsertLink={handleInsertLink}
                    uploading={uploading}
                    onUploadFile={handleUpload}
                  />
                )}
                {currentStep === 2 && (
                  <EditorStep2
                    fields={fields}
                    append={append}
                    remove={remove}
                    uploading={uploading}
                    onUploadFile={handleUpload}
                  />
                )}
                {currentStep === 3 && (
                  <EditorStep3
                    insertFormat={insertFormat}
                    onInsertLink={handleInsertLink}
                    uploading={uploading}
                    onUploadFile={handleUpload}
                  />
                )}
              </div>

              <EditorFooter
                currentStep={currentStep}
                isEdit={!!initialData}
                isPending={isPending}
                onPrevStep={handlePrevStep}
                onNextStep={handleNextStep}
              />
            </div>
          </form>

          {viewMode === "split" && (
            <SplitPaneHandle isDragging={isDragging} onStartResize={startResize} />
          )}

          {(viewMode === "split" || viewMode === "preview") && (
            <EditorPreview
              viewMode={viewMode}
              content={watchContent}
              options={previewOptions}
              solution={watchSolution}
              style={
                viewMode === "split" && isDesktop
                  ? { width: `${100 - editorWidth}%`, flex: "none" }
                  : undefined
              }
            />
          )}
        </div>
      </motion.div>
    </FormProvider>
  );
}

export { QuestionEditorModal };
