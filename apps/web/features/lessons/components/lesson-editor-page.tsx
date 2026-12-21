"use client";

import React, { useEffect, useMemo, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { motion } from "framer-motion";
import { useSearchParams } from "next/navigation";

import { SplitPaneHandle } from "@/components/ui/split-pane-handle";
import { useSplitPane } from "@/hooks/use-split-pane";
import { useModules } from "@/lib/queries";
import {
  LessonEditorSchema,
  type Lesson,
  type LessonVideoInput,
  type LessonEditorInput,
  type LessonEssayQuestionCreate,
} from "../types";
import { useLessonEditorActions } from "../hooks/use-lesson-editor-actions";
import { LessonVideoFormSection } from "./video/lesson-video-form-section";
import {
  LessonEssayFormSection,
  type EssayDraftPreview,
} from "./essay/lesson-essay-form-section";
import {
  LessonEditorHeader,
  LessonEditorStepper,
  LessonInfoStep,
  LessonContentStep,
  LessonPreviewPanel,
  LessonEditorFooter,
} from "./editor";
import type { LessonEditorStep } from "./editor/lesson-editor-stepper";

interface LessonEditorPageProps {
  initialData?: Lesson;
  lessonId?: string;
}

export function LessonEditorPage({ initialData }: LessonEditorPageProps) {
  const searchParams = useSearchParams();
  const defaultModuleId =
    searchParams.get("moduleId") || searchParams.get("module_id");
  const orderParam = searchParams.get("order");
  const defaultOrder = orderParam ? parseInt(orderParam, 10) : 1;

  const { data: modules = [] } = useModules();

  const stepParam = searchParams.get("step");
  const parsedStep: LessonEditorStep =
    stepParam === "2" ? 2 : stepParam === "3" ? 3 : stepParam === "4" ? 4 : 1;
  const [currentStep, setCurrentStep] = useState<LessonEditorStep>(parsedStep);
  const [viewMode, setViewMode] = useState<"split" | "editor" | "preview">("split");

  const { containerRef, editorWidth, isDragging, isDesktop, startResize } = useSplitPane({
    initialWidth: 55,
    minWidth: 25,
    maxWidth: 75,
  });

  const [videos, setVideos] = useState<LessonVideoInput[]>(
    initialData?.videos?.map((v, i) => ({
      id: v.id,
      title: v.title,
      url: v.url,
      description: v.description || "",
      order: v.order ?? i,
    })) || []
  );

  const [essayQuestions, setEssayQuestions] = useState<LessonEssayQuestionCreate[]>(
    initialData?.essay_questions?.map((q, i) => ({
      id: q.id,
      question_md: q.question_md,
      answer_md: q.answer_md,
      order: q.order ?? i,
    })) || []
  );
  const [essayDraft, setEssayDraft] = useState<EssayDraftPreview | null>(null);

  const methods = useForm<LessonEditorInput>({
    resolver: zodResolver(LessonEditorSchema),
    defaultValues: {
      name: initialData?.name || "",
      description: initialData?.description || "",
      order: initialData?.order || defaultOrder || 1,
      slug: initialData?.slug || "",
      content_md: initialData?.content_md || "",
      module_id: initialData?.module_id || defaultModuleId || null,
      videos: initialData?.videos || [],
    },
  });

  useEffect(() => {
    if (!initialData) return;
    if (initialData.videos) {
      setVideos(
        initialData.videos.map((v, i) => ({
          id: v.id,
          title: v.title,
          url: v.url,
          description: v.description || "",
          order: v.order ?? i,
        }))
      );
    }
    if (initialData.essay_questions) {
      setEssayQuestions(
        initialData.essay_questions.map((q, i) => ({
          id: q.id,
          question_md: q.question_md,
          answer_md: q.answer_md,
          order: q.order ?? i,
        }))
      );
    }
    methods.reset({
      name: initialData.name || "",
      description: initialData.description || "",
      order: initialData.order || defaultOrder || 1,
      slug: initialData.slug || "",
      content_md: initialData.content_md || "",
      module_id: initialData.module_id || defaultModuleId || null,
      videos: initialData.videos || [],
    });
  }, [initialData, defaultOrder, defaultModuleId, methods]);

  const {
    handleSubmit,
    watch,
    setValue,
    getValues,
    trigger,
    formState: { isSubmitting },
  } = methods;

  const {
    isEdit,
    isPendingMutation,
    isPendingImport,
    handleBack,
    handleImportNotionZip,
    onSubmit,
  } = useLessonEditorActions({
    initialData,
    videos,
    essayQuestions,
    getValues,
    setValue,
    setCurrentStep,
  });

  const watchContent = watch("content_md") || "";
  const watchName = watch("name") || "";
  const watchDescription = watch("description") || "";
  const watchModuleId = watch("module_id");

  const handleNextStep = async () => {
    if (currentStep === 1) {
      const isValid = await trigger(["name", "slug", "order", "module_id"]);
      if (isValid) setCurrentStep(2);
    } else if (currentStep === 2) {
      setCurrentStep(3);
    } else if (currentStep === 3) {
      setCurrentStep(4);
    }
  };

  const handlePrevStep = () => {
    setCurrentStep((prev) => (prev > 1 ? ((prev - 1) as LessonEditorStep) : 1));
  };

  const selectedModule = useMemo(
    () => modules.find((m) => m.id === watchModuleId),
    [modules, watchModuleId]
  );

  const isPending = isPendingMutation || isSubmitting;

  return (
    <motion.div
      initial={{ opacity: 0, y: 15 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: 15 }}
      className={`fixed inset-0 z-[100] bg-white dark:bg-navy-blue flex flex-col w-screen h-screen overflow-hidden text-left ${
        isDragging ? "select-none cursor-col-resize" : ""
      }`}
    >
      <div className="px-6 md:px-10 pt-6">
        <LessonEditorHeader
          isEdit={isEdit}
          isPending={isPending}
          viewMode={viewMode}
          onChangeViewMode={setViewMode}
          onBack={handleBack}
        />
      </div>

      <div
        ref={containerRef}
        className="flex-1 flex flex-col lg:flex-row overflow-hidden relative"
      >
        <form
          id="lesson-editor-form"
          onSubmit={handleSubmit(onSubmit)}
          className={`flex-1 flex flex-col custom-scrollbar ${
            currentStep === 3 ? "overflow-hidden" : "overflow-y-auto"
          } ${viewMode === "preview" ? "hidden" : ""}`}
          style={
            viewMode === "split" && isDesktop
              ? { width: `${editorWidth}%`, flex: "none" }
              : undefined
          }
        >
          <div
            className={`flex-1 px-6 md:px-10 py-6 w-full flex flex-col ${
              currentStep === 3 ? "overflow-hidden space-y-4" : "space-y-6"
            }`}
          >
            <LessonEditorStepper
              currentStep={currentStep}
              videoCount={videos.length}
              essayCount={essayQuestions.length}
              onSelectStep={async (targetStep) => {
                if (targetStep > 1) {
                  const isValid = await trigger(["name", "slug", "order", "module_id"]);
                  if (isValid) setCurrentStep(targetStep);
                } else {
                  setCurrentStep(1);
                }
              }}
            />

            {currentStep === 1 && (
              <LessonInfoStep
                methods={methods}
                modules={modules}
                isPendingImport={isPendingImport}
                onImportNotionZip={handleImportNotionZip}
              />
            )}

            {currentStep === 2 && (
              <div className="space-y-6 animate-in fade-in slide-in-from-bottom-2 duration-300">
                <div className="bg-gray-50/50 dark:bg-white/5 p-6 md:p-8 rounded-3xl border border-gray-100 dark:border-white/5">
                  <LessonVideoFormSection videos={videos} onChange={setVideos} />
                </div>
              </div>
            )}

            {currentStep === 3 && <LessonContentStep methods={methods} />}

            {currentStep === 4 && (
              <div className="space-y-6 animate-in fade-in slide-in-from-bottom-2 duration-300">
                <div className="bg-gray-50/50 dark:bg-white/5 p-6 md:p-8 rounded-3xl border border-gray-100 dark:border-white/5">
                  <LessonEssayFormSection
                    items={essayQuestions}
                    onChange={setEssayQuestions}
                    onDraftChange={setEssayDraft}
                  />
                </div>
              </div>
            )}

            <LessonEditorFooter
              currentStep={currentStep}
              videoCount={videos.length}
              essayCount={essayQuestions.length}
              isPending={isPending}
              isEdit={isEdit}
              onPrevStep={handlePrevStep}
              onNextStep={handleNextStep}
            />
          </div>
        </form>

        {viewMode === "split" && (
          <SplitPaneHandle isDragging={isDragging} onStartResize={startResize} />
        )}

        <LessonPreviewPanel
          name={watchName}
          description={watchDescription}
          content={watchContent}
          selectedModule={selectedModule}
          viewMode={viewMode}
          editorWidth={editorWidth}
          isDesktop={isDesktop}
          currentStep={currentStep}
          essayQuestions={essayQuestions}
          essayDraft={essayDraft}
        />
      </div>
    </motion.div>
  );
}
