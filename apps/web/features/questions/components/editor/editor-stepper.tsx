"use client";

import React from "react";
import { ArrowLeft, ArrowRight, CheckCircle2, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";

export type QuestionEditorStep = 1 | 2 | 3;

const STEPS: { step: QuestionEditorStep; label: string }[] = [
  { step: 1, label: "Câu hỏi" },
  { step: 2, label: "Đáp án" },
  { step: 3, label: "Lời giải" },
];

interface EditorStepperProps {
  currentStep: QuestionEditorStep;
  onSelectStep: (step: QuestionEditorStep) => void;
}

export function EditorStepper({ currentStep, onSelectStep }: EditorStepperProps) {
  return (
    <div className="flex items-center justify-between border-b border-gray-100 dark:border-white/5 pb-6 mb-8 shrink-0">
      <div className="flex items-center gap-3">
        {STEPS.map(({ step, label }, index) => (
          <React.Fragment key={step}>
            {index > 0 && (
              <div className="w-8 h-0.5 bg-gray-100 dark:bg-white/5" />
            )}
            <button
              type="button"
              onClick={() => onSelectStep(step)}
              className="flex items-center gap-2 text-left group"
            >
              <span
                className={`size-7 rounded-xl flex items-center justify-center font-black text-xs transition-all ${
                  currentStep === step
                    ? "bg-primary text-white shadow-lg shadow-primary/20 scale-110"
                    : "bg-gray-100 dark:bg-white/10 text-gray-navy group-hover:scale-105"
                }`}
              >
                {step}
              </span>
              <span
                className={`text-xs font-black uppercase tracking-wider transition-colors ${
                  currentStep === step
                    ? "text-primary"
                    : "text-gray-navy group-hover:text-dark-blue dark:group-hover:text-white"
                }`}
              >
                {label}
              </span>
            </button>
          </React.Fragment>
        ))}
      </div>
    </div>
  );
}

interface EditorFooterProps {
  currentStep: QuestionEditorStep;
  isEdit: boolean;
  isPending: boolean;
  onPrevStep: () => void;
  onNextStep: (e: React.MouseEvent) => void;
}

export function EditorFooter({
  currentStep,
  isEdit,
  isPending,
  onPrevStep,
  onNextStep,
}: EditorFooterProps) {
  return (
    <div className="mt-8 pt-6 border-t border-gray-100 dark:border-white/5 flex items-center justify-between shrink-0">
      <div>
        {currentStep > 1 && (
          <Button
            type="button"
            variant="ghost"
            onClick={onPrevStep}
            className="py-6 px-8 rounded-2xl font-bold flex items-center gap-2 text-gray-navy hover:text-dark-blue dark:hover:text-white"
          >
            <ArrowLeft className="size-4" /> Quay lại
          </Button>
        )}
      </div>

      <div className="flex items-center gap-3">
        {currentStep < 3 ? (
          <Button
            key="next-footer"
            type="button"
            onClick={onNextStep}
            className="py-6 px-10 rounded-2xl bg-primary text-white font-bold flex items-center gap-2 shadow-xl shadow-primary/20 transition-all hover:scale-105 active:scale-95"
          >
            Tiếp theo <ArrowRight className="size-4" />
          </Button>
        ) : (
          <Button
            key="submit-footer"
            form="question-form"
            type="submit"
            disabled={isPending}
            className="py-6 px-12 rounded-2xl bg-primary text-white font-bold flex items-center gap-2 shadow-xl shadow-primary/20 transition-all hover:scale-105 active:scale-95"
          >
            {isPending ? (
              <Loader2 className="size-5 animate-spin" />
            ) : (
              <CheckCircle2 className="size-5" />
            )}
            {isEdit ? "Cập nhật câu hỏi" : "Lưu câu hỏi"}
          </Button>
        )}
      </div>
    </div>
  );
}
