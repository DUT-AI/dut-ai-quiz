"use client";

import { Dialog } from "radix-ui";
import { AlertCircle, Gamepad2, Heart, Loader2, Move, Play, Timer, Trophy, X } from "lucide-react";
import { Button, buttonVariants } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { useMotionPlayMode } from "../hooks/use-motion-play-mode";
import { useMotionQuiz } from "../hooks/use-motion-quiz";
import { MotionCameraPreview } from "./motion-camera-preview";
import { MotionQuestionPanel } from "./motion-question-panel";
import { MotionQuizControls } from "./motion-quiz-controls";

export function MotionQuizPreview({ lessonSlug, lessonName }: { lessonSlug: string; lessonName: string }) {
  const { isPlaying, changePlayMode } = useMotionPlayMode();
  const quiz = useMotionQuiz(lessonSlug, isPlaying);
  const { state, question, selectedId, selectedOption, camera, motion, inputLocked, selectOption, startCamera, gamification } = quiz;
  const loading = state.phase === "loading";

  function changeOpen(open: boolean) {
    changePlayMode(open);
    if (open) quiz.play();
  }

  const controls = <MotionQuizControls state={state} onNext={quiz.next} onConfirm={quiz.submitSelection} onRestart={quiz.restart} canConfirm={Boolean(selectedId) && !inputLocked} compact={isPlaying} />;
  const board = (
    <div className="space-y-4">
      {state.error && <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-destructive/30 bg-destructive/5 p-4 text-sm text-destructive">
        <span className="flex items-center gap-2"><AlertCircle className="size-5 shrink-0" />{state.error}</span>
        <Button variant="outline" onClick={quiz.retry} disabled={loading}>Thử tải lại</Button>
      </div>}
      {gamification && <div className="flex flex-wrap items-center gap-x-6 gap-y-2 rounded-2xl border border-border bg-card px-5 py-3 text-sm" aria-label="Trạng thái phiên chơi">
        <span className="flex items-center gap-2"><Trophy className="size-4 text-primary" /><strong>{gamification.points ?? 0}</strong> điểm</span>
        <span className="flex items-center gap-2"><Heart className="size-4 text-rose-500" /><strong>{gamification.lives ?? 0}</strong> mạng</span>
        <span>{gamification.correct_count ?? 0} câu đúng</span>
        {isPlaying && state.phase === "ready" && <span className="ml-auto flex items-center gap-2" aria-label="Thời gian còn lại"><Timer className="size-4 text-primary" /><strong>{quiz.remaining ?? state.question?.time_limit ?? 60}</strong> giây</span>}
      </div>}
      {state.phase === "complete" ? <section className="flex min-h-[360px] flex-col items-center justify-center gap-4 rounded-3xl border border-primary/20 bg-primary/5 p-8 text-center" aria-label="Kết quả phiên chơi">
        <Trophy className="size-14 text-primary" />
        <h3 className="text-3xl font-bold">Đã kết thúc phiên chơi</h3>
        <p className="text-lg">{gamification?.points ?? 0} điểm · {gamification?.correct_count ?? 0} câu đúng</p>
        <p className="max-w-lg text-sm text-muted-foreground">Kết quả đã được lưu vào phiên game của bài học. Nhấn Chơi lại để bắt đầu lượt mới.</p>
      </section> : <div className={cn("grid items-stretch gap-5", isPlaying ? "min-h-0 gap-4 md:grid-cols-[minmax(0,0.85fr)_minmax(0,1.15fr)]" : "lg:grid-cols-[minmax(0,0.85fr)_minmax(0,1.15fr)]")}>
        <MotionCameraPreview option={selectedOption} camera={camera} compact={isPlaying} onStart={startCamera} canStart={state.phase === "ready"} />
        {question ? <MotionQuestionPanel question={question} questionNumber={state.questionIndex + 1} lessonName={lessonName} selectedId={selectedId} onSelect={selectOption} compact={isPlaying} feedback={motion} result={state.result} cameraActive={camera.phase === "running"} inputLocked={inputLocked || !isPlaying} submitting={state.phase === "submitting"} /> : <section className="flex min-h-[360px] flex-col items-center justify-center gap-4 rounded-3xl border border-border bg-card p-8 text-center">
          {loading ? <Loader2 className="size-12 animate-spin text-primary" /> : <Gamepad2 className="size-12 text-primary" />}
          <h3 className="text-2xl font-bold">{loading ? "Đang tải phiên chơi" : state.error ? "Chưa tải được dữ liệu game" : "Sẵn sàng vận động?"}</h3>
          <p className="max-w-md text-sm leading-relaxed text-muted-foreground">{loading ? "Vui lòng đợi trong giây lát." : state.error ? "Hãy thử tải lại để kết nối với phiên chơi của bạn." : `Nhấn Play để nhận câu hỏi của bài “${lessonName}”. Mỗi đáp án sẽ tương ứng với một tư thế.`}</p>
        </section>}
      </div>}
      {motion.error && <p role="alert" className="text-sm text-destructive">{motion.error}</p>}
    </div>
  );

  return (
    <Dialog.Root open={isPlaying} onOpenChange={changeOpen}>
      <div className="space-y-6 text-foreground">
        <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div className="flex items-start gap-3">
            <span className="flex size-12 shrink-0 items-center justify-center rounded-2xl bg-primary/10 text-primary"><Gamepad2 className="size-6" /></span>
            <div>
              <div className="flex flex-wrap items-center gap-3">
                <h2 className="text-2xl font-bold text-dark-blue dark:text-foreground">Game vui</h2>
                <span className="rounded-full border border-primary/20 bg-primary/5 px-2.5 py-1 text-xs font-bold text-primary">Camera AI</span>
              </div>
              <p className="mt-1 text-base text-muted-foreground">Vận động một chút. Ghi nhớ nhiều hơn.</p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-4">
            <div className="flex items-center gap-2 text-sm text-muted-foreground"><Move className="size-4 text-primary" />Chọn đáp án bằng tư thế</div>
            <Dialog.Trigger disabled={loading || state.phase === "submitting"} className={buttonVariants({ className: "h-11 gap-2 rounded-xl px-6 text-base" })}>
              <Play className="size-4" fill="currentColor" />Play
            </Dialog.Trigger>
          </div>
        </header>
        {!isPlaying && <>{board}{controls}</>}
      </div>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-[100] bg-background" />
        <Dialog.Content aria-describedby="motion-play-description" className="fixed inset-0 z-[101] flex h-[100dvh] flex-col gap-3 overflow-hidden bg-background p-3 text-foreground outline-none sm:gap-4 sm:p-5">
          <header className="flex shrink-0 items-center justify-between gap-3">
            <div className="flex min-w-0 items-center gap-3">
              <Gamepad2 className="size-6 shrink-0 text-primary" aria-hidden="true" />
              <div>
                <Dialog.Title className="text-xl font-bold">Game vui</Dialog.Title>
                <Dialog.Description id="motion-play-description" className="text-sm text-muted-foreground">{camera.phase === "running" ? "Camera đang hoạt động · Giữ tư thế 1,5 giây để gửi đáp án" : "Bật camera để chọn đáp án bằng chuyển động"}</Dialog.Description>
              </div>
            </div>
            <Dialog.Close className={buttonVariants({ variant: "outline", className: "h-10 shrink-0 gap-2 rounded-xl px-3" })} aria-label="Thoát màn hình chơi">
              <X className="size-4" />Thoát<span className="hidden text-xs text-muted-foreground sm:inline">Esc</span>
            </Dialog.Close>
          </header>
          <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain rounded-3xl">{board}</div>
          {controls}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
