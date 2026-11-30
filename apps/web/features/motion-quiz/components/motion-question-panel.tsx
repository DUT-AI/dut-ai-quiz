import { Check, Hand, MousePointer2 } from "lucide-react";
import { Markdown } from "@/components/markdown";
import { cn } from "@/lib/utils";
import type { GamificationAnswerResult } from "@/features/game/types";
import type { MotionFeedback } from "../contracts";
import type { MotionQuestionView } from "../presentation/question-view";
import { PoseIllustration } from "./pose-illustration";

interface MotionQuestionPanelProps {
  question: MotionQuestionView;
  questionNumber: number;
  lessonName: string;
  selectedId: string | null;
  onSelect: (id: string) => void;
  compact?: boolean;
  feedback?: MotionFeedback;
  result: GamificationAnswerResult | null;
  cameraActive?: boolean;
  inputLocked?: boolean;
  submitting?: boolean;
}

export function MotionQuestionPanel({ question, questionNumber, lessonName, selectedId, onSelect, compact = false, feedback, result, cameraActive = false, inputLocked = false, submitting = false }: MotionQuestionPanelProps) {
  const progress = Math.min(1, Math.max(0, feedback?.holdProgress ?? 0));
  return (
    <section aria-labelledby="motion-question-title" className={cn("flex flex-col rounded-3xl border border-border bg-card p-5 shadow-sm", !compact && "sm:p-7")}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="rounded-full bg-primary/10 px-3 py-1.5 text-xs font-bold uppercase tracking-wider text-primary">Câu hỏi {String(questionNumber).padStart(2, "0")}</span>
        <span className="text-xs text-muted-foreground">{lessonName}</span>
      </div>
      <div id="motion-question-title" className={cn("mb-3 text-2xl font-bold leading-snug text-dark-blue dark:text-foreground", compact ? "mt-4" : "mt-6 sm:text-3xl")}>
        <Markdown content={question.title} />
      </div>
      {!compact && <p className="mb-6 text-sm leading-relaxed text-muted-foreground">Mỗi đáp án là một động tác. Giữ tư thế 1,5 giây để gửi đáp án.</p>}
      <div role="group" aria-label="Các đáp án và động tác tương ứng" className={cn("grid grid-cols-1 gap-3 sm:grid-cols-2", compact && "md:flex-1")}>
        {question.options.map((option, index) => {
          const selected = option.id === selectedId;
          const correct = result?.correct_option_id === option.id;
          const wrong = Boolean(result && selected && !result.is_correct);
          return (
            <button key={option.id} type="button" aria-pressed={selected} disabled={inputLocked} onClick={() => onSelect(option.id)} className={cn(
              "relative flex items-start gap-3 rounded-2xl border p-4 text-left transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-background",
              compact ? "min-h-[112px]" : "min-h-[154px]",
              correct || (selected && !wrong) ? "border-primary bg-primary/5 ring-1 ring-primary" : wrong ? "border-destructive bg-destructive/5" : "border-border bg-muted/30 hover:border-primary/50 hover:bg-primary/5",
            )}>
              <div className="min-w-0 flex-1">
                <span className={cn("mb-3 flex size-7 items-center justify-center rounded-lg text-sm font-bold", selected ? "bg-primary text-primary-foreground" : "border border-border bg-background text-muted-foreground")}>{String.fromCharCode(65 + index)}</span>
                <Markdown content={option.label} className="pointer-events-none text-base font-bold leading-snug" />
                <span className="mt-2 block text-sm leading-snug text-muted-foreground">{option.instruction}</span>
                {correct && <span className="mt-2 block text-xs font-bold text-primary">Đáp án đúng</span>}
              </div>
              <PoseIllustration action={option.action} className={cn("mt-5 h-20 w-14 shrink-0", selected ? "text-primary" : "text-primary/60")} />
              {(selected || correct) && <Check className="absolute right-3 top-3 size-4 text-primary" aria-hidden="true" />}
            </button>
          );
        })}
      </div>
      {!result && <div className="mt-5 rounded-xl border border-border px-4 py-3">
        <div className="mb-2 flex justify-between gap-3 text-sm">
          <span className="font-semibold">Tiến độ giữ tư thế</span>
          <span className="text-muted-foreground">{(progress * 1.5).toLocaleString("vi-VN", { maximumFractionDigits: 1 })} / 1,5 giây</span>
        </div>
        <div role="progressbar" aria-label="Tiến độ giữ tư thế" aria-valuenow={Math.round(progress * 100)} aria-valuemin={0} aria-valuemax={100} className="h-2 overflow-hidden rounded-full bg-primary/10">
          <div className="h-full rounded-full bg-primary" style={{ width: `${progress * 100}%` }} />
        </div>
      </div>}
      <div className={cn("mt-4 flex items-start gap-2.5 rounded-xl px-4 py-3 text-sm leading-relaxed", result ? result.is_correct ? "bg-primary/10 text-primary" : "bg-destructive/10 text-destructive" : "bg-muted/50 text-muted-foreground")} role="status">
        {selectedId ? <Hand className="mt-0.5 size-4 shrink-0" /> : <MousePointer2 className="mt-0.5 size-4 shrink-0" />}
        <span>{result ? `${result.is_correct ? "Chính xác!" : selectedId === "" ? "Đã hết thời gian." : "Chưa chính xác."} +${result.points_gained} điểm. Đáp án đã được lưu.` : submitting ? "Đang gửi và lưu đáp án…" : cameraActive ? "Làm động tác cạnh đáp án và giữ liên tục 1,5 giây để gửi." : compact ? "Chọn một đáp án rồi nhấn Xác nhận đáp án, hoặc bật camera để trả lời bằng chuyển động." : "Nhấn Play để tiếp tục phiên chơi và trả lời câu hỏi của bài học."}</span>
      </div>
    </section>
  );
}