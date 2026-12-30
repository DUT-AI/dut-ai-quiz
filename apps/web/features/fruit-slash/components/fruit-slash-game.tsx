"use client";

import { useEffect, useRef, useState } from "react";
import type { Game } from "phaser";
import Image from "next/image";
import { Button } from "@/components/ui/button";
import { Markdown } from "@/components/markdown";
import { FRUIT_GROUPS } from "../fruit-catalog";
import { useHandCamera } from "../hooks/use-hand-camera";
import { useFruitQuiz } from "../hooks/use-fruit-quiz";
import { createFruitScene, type FruitSceneControls } from "../engine/fruit-scene";

export function FruitSlashGame({ lessonSlug, lessonName }: { lessonSlug: string; lessonName: string }) {
  const quiz = useFruitQuiz(lessonSlug);
  return <FruitSlashPlayer quiz={quiz} lessonName={lessonName} />;
}

export function FruitSlashPlayer({ quiz, lessonName, demo = false }: {
  quiz: ReturnType<typeof useFruitQuiz>; lessonName: string; demo?: boolean;
}) {
  const { state, playing, gamification, beginQuestion } = quiz;
  const question = state.question;
  const containerRef = useRef<HTMLDivElement>(null);
  const controlsRef = useRef<FruitSceneControls | null>(null);
  const [attempt, setAttempt] = useState(0);
  const [readyKey, setReadyKey] = useState<string | null>(null);
  const [failure, setFailure] = useState<{ key: string; message: string } | null>(null);
  const optionIdsKey = JSON.stringify(question?.options?.map((option) => option.id) ?? []);
  const sceneKey = question && state.session ? `${state.session.id}:${question.id}:${state.questionIndex}:${optionIdsKey}:${attempt}` : null;
  const sceneReady = Boolean(sceneKey && readyKey === sceneKey);
  const graphicsError = failure?.key === sceneKey ? failure?.message : null;
  const camera = useHandCamera(playing && state.phase !== "complete" && state.phase !== "error" && !graphicsError,
    (frame) => controlsRef.current?.updateHand(frame));
  const resetHandPointer = camera.resetPointer;
  const handModeRef = useRef(false);
  handModeRef.current = camera.status.phase === "running";
  const canAnswer = playing && sceneReady && !graphicsError && state.phase === "ready" && state.startedAt !== null;
  const canAnswerRef = useRef(false);
  canAnswerRef.current = Boolean(canAnswer);
  const submitRef = useRef(quiz.submit);
  submitRef.current = quiz.submit;

  useEffect(() => {
    const container = containerRef.current;
    if (!container || !sceneKey) return;
    let cancelled = false;
    let game: Game | undefined;
    const mount = document.createElement("div");
    mount.style.cssText = "width:100%;height:100%";
    container.appendChild(mount);
    setReadyKey(null);
    setFailure(null);

    async function start() {
      const { default: Phaser } = await import("phaser");
      if (cancelled) return;
      const Scene = createFruitScene(Phaser, JSON.parse(optionIdsKey) as string[],
        (optionId) => { if (!cancelled && canAnswerRef.current) submitRef.current(optionId); },
        (controls) => {
          if (cancelled) return;
          controlsRef.current = controls;
          controls.setHandMode(handModeRef.current);
          controls.setEnabled(canAnswerRef.current);
          resetHandPointer();
          setReadyKey(sceneKey);
        }, (message) => {
          if (!cancelled) setFailure({ key: sceneKey!, message });
        });
      game = new Phaser.Game({
        type: Phaser.AUTO, parent: mount, width: 960, height: 540,
        transparent: true, audio: { noAudio: true },
        scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH },
        scene: [Scene],
      });
    }

    void start().catch((error: unknown) => {
      if (!cancelled) setFailure({ key: sceneKey!, message: error instanceof Error ? error.message : "Không khởi tạo được sân chơi." });
    });
    return () => {
      cancelled = true;
      controlsRef.current = null;
      game?.destroy(true);
      mount.remove();
    };
  }, [sceneKey, optionIdsKey, resetHandPointer]);

  useEffect(() => {
    controlsRef.current?.setHandMode(camera.status.phase === "running");
    controlsRef.current?.setEnabled(Boolean(canAnswer));
  }, [canAnswer, camera.status.phase, sceneReady]);

  useEffect(() => {
    if (sceneReady && !graphicsError && playing && state.phase === "ready" && state.startedAt === null) beginQuestion();
  }, [sceneReady, graphicsError, playing, state.phase, state.startedAt, beginQuestion]);

  const busy = state.phase === "loading" || state.phase === "submitting";
  const total = state.session?.question_limit ?? 0;
  const result = state.result;
  const complete = state.phase === "complete";
  const correctOption = result ? question?.options?.find((option) => option.id === result.correct_option_id) : null;
  const resultTitle = state.selectedId === "" ? "Đã hết thời gian." : result?.is_correct ? "Chính xác!" : "Chưa chính xác.";

  return (
    <section className="space-y-5">
      {demo && <p className="rounded-xl border border-primary/30 bg-primary/5 px-4 py-3 text-sm font-semibold">Demo không cần backend · Câu hỏi mẫu và điểm chỉ lưu trong lượt này.</p>}
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Quiz chém hoa quả</h1>
          <p className="mt-1 text-sm text-muted-foreground">{lessonName} · Chém quả có màu của đáp án bạn chọn.</p>
        </div>
        {playing ? <Button variant="outline" onClick={quiz.exit}>Thoát màn hình chơi</Button>
          : !complete && <Button disabled={busy || !quiz.available || state.phase === "error"} onClick={() => { void quiz.play(); }}>
            {state.session ? "Tiếp tục" : "Bắt đầu"}
          </Button>}
      </header>

      <div className="flex flex-wrap gap-x-5 gap-y-2 rounded-xl border border-border p-3 text-sm" aria-label="Trạng thái phiên chơi">
        <span>{total ? `Câu ${Math.min(state.questionIndex + 1, total)} / ${total}` : "Chưa bắt đầu"}</span>
        <span><strong>{gamification?.points ?? 0}</strong> điểm</span>
        <span>{gamification?.correct_count ?? 0} câu đúng</span>
        {gamification && <span>{gamification.lives} mạng · {gamification.gold} vàng</span>}
        {playing && state.phase === "ready" && <span aria-label="Thời gian còn lại" className="font-bold">
          {state.startedAt === null ? "Đang chuẩn bị…" : `${quiz.remaining ?? question?.time_limit ?? 0} giây`}
        </span>}
      </div>

      {state.error && <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-destructive/40 p-4 text-sm text-destructive">
        <p>{state.error}</p><Button variant="outline" disabled={busy} onClick={quiz.retry}>Thử lại kết nối</Button>
      </div>}
      {graphicsError && <div role="alert" className="flex flex-wrap items-center gap-3 text-destructive">
        <p>{graphicsError}</p><Button variant="outline" onClick={() => setAttempt((value) => value + 1)}>Tải lại sân chơi</Button>
      </div>}

      {!complete && <section aria-label="Điều khiển bằng bàn tay" className="flex flex-wrap items-center gap-4 rounded-2xl border border-border bg-card p-4">
        <div className="min-w-[200px] flex-1 space-y-2">
          <h2 className="font-semibold">Điều khiển bằng ngón trỏ</h2>
          <p role="status" className="text-sm text-muted-foreground">
            {camera.status.phase === "running"
              ? camera.tracking ? "Đã thấy bàn tay · Quét nhanh ngón trỏ qua quả để chém." : "Đang tìm bàn tay · Giơ một tay trước camera."
              : !playing ? "Bắt đầu lượt chơi để bật camera, hoặc chơi bằng chuột/cảm ứng."
              : camera.status.phase === "error" ? "Bạn vẫn có thể chơi bằng chuột hoặc cảm ứng." : camera.status.message}
          </p>
          <p className="text-xs text-muted-foreground">Hình ảnh camera được xử lý trên máy và không tải lên server.</p>
          {camera.status.phase === "error" && <p role="alert" className="text-sm text-destructive">{camera.status.message}</p>}
        </div>
        <Button variant={camera.status.phase === "running" ? "outline" : "default"}
          disabled={camera.status.phase !== "running" && camera.status.phase !== "loading" && (!playing || !sceneReady || !question || Boolean(graphicsError) || state.phase === "error")}
          onClick={camera.status.phase === "running" || camera.status.phase === "loading" ? camera.stop : camera.start}>
          {camera.status.phase === "loading" ? "Hủy bật camera" : camera.status.phase === "running" ? "Tắt camera" : camera.status.phase === "error" ? "Thử lại camera" : "Bật camera"}
        </Button>
      </section>}

      {complete && <div className="space-y-4 rounded-2xl border border-border bg-card p-8 text-center" role="status">
        <h2 className="text-2xl font-bold">Hoàn thành lượt chơi!</h2>
        <p>{gamification?.correct_count ?? 0} câu đúng · {gamification?.points ?? 0} điểm.</p>
        {!demo && gamification && <p className="text-sm">Điểm xếp hạng: {gamification.final_score}</p>}
        <p className="text-sm text-muted-foreground">{demo ? "Kết quả demo chỉ lưu trong lượt chơi này." : "Kết quả đã được lưu vào phiên game của bài học."}</p>
        <Button onClick={quiz.restart}>Chơi lại</Button>
      </div>}

      {!complete && question && <>
        <div id="fruit-question-title" className="text-xl font-semibold"><Markdown content={question.content} /></div>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2" aria-label="Các đáp án">
          {question.options?.map((option, index) => {
            const style = FRUIT_GROUPS[index];
            const correct = Boolean(result) && option.id === result?.correct_option_id;
            const chosen = state.selectedId === option.id;
            return <button key={option.id} type="button" disabled={!canAnswer}
              onClick={() => controlsRef.current?.choose(option.id)}
              className="flex items-center gap-3 rounded-xl border-2 p-4 text-left shadow-sm transition-transform hover:enabled:-translate-y-0.5 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:cursor-default"
              style={{ backgroundColor: style.color, color: style.textColor,
                borderColor: correct ? "#ffffff" : chosen && result && !result.is_correct ? "#991b1b" : style.color,
                boxShadow: correct ? "0 0 0 2px #22c55e" : undefined }}
              aria-label={`${option.text}. Chém quả màu ${style.name}: ${style.fruits.map((fruit) => fruit.name).join(", ")}`}>
              <span aria-hidden="true" className="flex shrink-0 -space-x-3">
                {style.fruits.map((fruit) => <Image key={fruit.key} src={fruit.path} alt="" width={44} height={44} className="size-11 object-contain drop-shadow-md" />)}
              </span>
              <span className="min-w-0 flex-1">
                <Markdown content={option.text} className="pointer-events-none font-bold" />
                <span className="mt-0.5 block text-xs opacity-90">{style.fruits.map((fruit) => fruit.name).join(" · ")} — màu {style.name}</span>
              </span>
              {correct ? <span className="text-sm font-semibold">✓ Đúng</span> : chosen ? <span className="text-sm font-semibold">Đã chọn</span> : null}
            </button>;
          })}
        </div>
      </>}

      {/* This video node persists through loading, results and question changes. */}
      <div hidden={complete} role="group" aria-label="Sân chơi kết hợp camera" className="relative isolate overflow-hidden rounded-2xl bg-[#0f172a]">
        <video ref={camera.videoRef} muted playsInline autoPlay aria-label="Camera nền sân chơi, lật gương"
          aria-hidden={camera.status.phase !== "running"} className="pointer-events-none absolute inset-0 h-full w-full object-cover"
          style={{ transform: "scaleX(-1)", opacity: camera.status.phase === "running" ? 1 : 0 }} />
        <div aria-hidden="true" className="pointer-events-none absolute inset-0 z-[1] bg-gradient-to-b from-black/45 via-transparent to-black/20" />
        <div ref={containerRef} role="img" aria-label="Sân chơi hoa quả theo bốn nhóm màu cam, xanh lá, vàng và tím; có thể dùng các nút đáp án phía trên thay thế."
          className="relative z-10" style={{ width: "100%", aspectRatio: "16 / 9", touchAction: "none" }} />
        {camera.status.phase === "running" && <p className="pointer-events-none absolute bottom-3 left-3 z-20 rounded-full bg-black/75 px-3 py-1.5 text-xs text-white">
          {camera.tracking ? "● Đã thấy tay · Chém bằng ngón trỏ" : "● Camera đang bật · Giơ một tay vào khung hình"}
        </p>}
        {playing && (busy || (!sceneReady && question && !graphicsError)) && <p role="status" className="absolute inset-0 z-20 flex items-center justify-center bg-black/60 text-white">
          {state.phase === "submitting" ? demo ? "Đang chốt đáp án…" : "Đang lưu đáp án…" : "Đang tải sân chơi…"}
        </p>}
        {playing && state.phase === "result" && result && <div role="status" className="absolute inset-0 z-30 flex flex-col items-center justify-center gap-3 bg-black/75 p-5 text-center text-white">
          <p className="text-2xl font-bold sm:text-3xl">{resultTitle} {result.points_gained >= 0 ? "+" : ""}{result.points_gained} điểm.</p>
          {correctOption && <div className="max-w-xl text-sm">Đáp án đúng: <Markdown content={correctOption.text} /></div>}
          <p className="text-sm text-white/80">{demo ? "Đã chốt đáp án." : "Đáp án đã được lưu."} {result.is_game_over ? "Đang chuyển tới kết quả…" : "Tự động chuyển câu sau 1,5 giây…"}</p>
        </div>}
        {(!playing || state.phase === "error" || graphicsError) && <div className="absolute inset-0 z-30 flex flex-col items-center justify-center gap-3 bg-black/75 p-5 text-center text-white">
          <h2 className="text-2xl font-bold">{state.phase === "error" || graphicsError ? "Chưa thể tiếp tục lượt chơi" : "Sẵn sàng chém hoa quả?"}</h2>
          <p className="max-w-lg text-sm">{state.phase === "error" || graphicsError ? "Hãy dùng nút thử lại phía trên. Game sẽ kiểm tra đáp án đã được lưu trước khi tiếp tục."
            : state.startedAt !== null ? "Thời gian của câu đang làm vẫn tiếp tục. Nhấn Tiếp tục để trở lại."
            : "Nhấn Bắt đầu ở phía trên. Khi sân chơi sẵn sàng, thời gian trả lời sẽ bắt đầu."}</p>
        </div>}
      </div>
      <p className="text-xs text-muted-foreground">{demo ? "Đây là lượt demo với 3 câu hỏi mẫu, không gửi kết quả lên server hoặc bảng xếp hạng." : "Chế độ này dùng chung phiên chơi và kết quả của bài học với các game khác."} Thoát màn hình sẽ tắt camera; thời gian của câu đang làm vẫn tiếp tục.</p>
    </section>
  );
}
