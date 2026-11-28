import { ArrowRight, Check, Loader2, RotateCcw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import type { MotionGameState } from "../application/motion-game-session";

export function MotionQuizControls({ state, onNext, onConfirm, onRestart, canConfirm, compact = false }: {
  state: MotionGameState;
  onNext: () => void;
  onConfirm: () => void;
  onRestart: () => void;
  canConfirm: boolean;
  compact?: boolean;
}) {
  const total = state.session?.question_limit ?? 0;
  const answered = state.result?.updated_gamification.last_question_index ?? state.questionIndex;
  const busy = state.phase === "loading" || state.phase === "submitting";
  return (
    <footer className={cn("flex shrink-0 flex-col justify-between gap-3 rounded-2xl border border-border bg-muted/30 px-4 py-3 sm:flex-row sm:items-center", !compact && "px-5 py-4")}>
      <div className="text-sm font-semibold" role="status">
        {busy ? <span className="flex items-center gap-2"><Loader2 className="size-4 animate-spin" />{state.phase === "submitting" ? "Đang lưu đáp án…" : "Đang tải phiên chơi…"}</span> : total ? <span>{Math.min(answered, total)} / {total} <span className="font-normal text-muted-foreground">câu đã trả lời</span></span> : <span className="font-normal text-muted-foreground">Sẵn sàng học bằng chuyển động</span>}
      </div>
      <div className="flex flex-wrap items-center gap-2 sm:gap-3">
        {compact && state.phase === "ready" && <Button disabled={!canConfirm} onClick={onConfirm} className="h-10 gap-2 rounded-xl px-5"><Check className="size-4" />Xác nhận đáp án</Button>}
        {state.phase === "result" && compact && <Button onClick={onNext} className="h-10 gap-2 rounded-xl px-5">{state.result?.is_game_over ? "Xem kết quả" : "Câu tiếp theo"}<ArrowRight className="size-4" /></Button>}
        {state.phase === "complete" && compact && <Button onClick={onRestart} className="h-10 gap-2 rounded-xl px-5"><RotateCcw className="size-4" />Chơi lại</Button>}
      </div>
    </footer>
  );
}
