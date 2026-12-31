"use client";

import { useEffect, useState } from "react";
import { useFaceCamera } from "../hooks/use-face-camera";
import { useFaceRecognition } from "../hooks/use-face-recognition";
import { RecognitionPanel } from "./recognition-panel";
import { RecognitionControls } from "./recognition-controls";
import { useQuizTest } from "../hooks/use-quiz-test";
import { QuizTestPanel } from "./quiz-test-panel";
import { EXPRESSION_LABELS, EXPRESSION_EMOJIS } from "../config/recognition";

const guides = [
  ["smile", "mouthSmileLeft", "mouthSmileRight"],
  ["mouthOpen", "jawOpen", "mouthFunnel"],
  ["wink", "eyeBlinkLeft", "eyeBlinkRight"],
  ["browRaise", "browInnerUp", "browOuterUpLeft", "browOuterUpRight"],
] as const;

export function FacePlayground() {
  const [tab, setTab] = useState("Recognition");
  const quiz = useQuizTest();
  const recognition = useFaceRecognition(tab === "Recognition" ||
    (quiz.state.phase === "answering" && !quiz.state.paused), (expression, capturedAt) => {
    if (tab === "Quiz Test") quiz.confirm(expression, capturedAt);
  });
  const camera = useFaceCamera(recognition.onFrame, () => { recognition.reset(); quiz.session.pause(); });
  const resetRecognition = recognition.reset;
  useEffect(() => { resetRecognition(); }, [quiz.state.turnKey, resetRecognition]);
  const running = camera.phase === "running";
  const scores = camera.frame?.scores ?? {};
  const tracking = !running ? "Camera chưa chạy" : !camera.frame ? "Đang chờ dữ liệu"
    : camera.frame.faces === 0 ? "Chưa thấy khuôn mặt"
      : camera.frame.faces > 1 ? "Chỉ để một người trong khung hình" : "Đã theo dõi một khuôn mặt";
  const button = "rounded-xl border border-slate-600 px-4 py-2 text-sm hover:bg-slate-800 focus-visible:outline focus-visible:outline-2 focus-visible:outline-cyan-300";
  function meter(name: string) {
    const value = scores[name];
    return <div key={name} className="space-y-1 py-2">
      <div className="flex justify-between gap-3 text-xs"><span>{name}</span><span className="rounded bg-white px-1 tabular-nums text-black">{value === undefined ? "—" : value.toFixed(3)}</span></div>
      <meter aria-label={name} min={0} max={1} value={value ?? 0} className="block h-2 w-full accent-cyan-400" />
    </div>;
  }
  return <main className="min-h-screen bg-slate-950 p-5 text-slate-100 md:p-10">
    <div className="mx-auto max-w-6xl space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div><p className="text-sm text-cyan-300">Công cụ phát triển</p><h1 className="mt-1 text-3xl font-semibold">Face Quiz Playground</h1></div>
        <button className={button} onClick={camera.phase === "starting" || running ? camera.stop : camera.start}>
          {camera.phase === "starting" ? "Hủy khởi động" : running ? "Tắt camera" : "Bật camera"}
        </button>
      </header>
      <div role="tablist" aria-label="Chế độ kiểm thử" className="flex gap-2 border-b border-slate-700 pb-3">
        {["Recognition", "Quiz Test"].map(name => <button key={name} id={"tab-" + name.replace(" ", "-")} role="tab" aria-selected={tab === name}
          aria-controls="test-panel" className={button + (tab === name ? " bg-slate-800 text-cyan-300" : "")} onClick={() => {
            if (name === tab) return;
            quiz.session.pause(); recognition.reset(); setTab(name);
          }}>{name}</button>)}
      </div>
      {camera.error && <p role="alert" className="rounded-xl border border-rose-700 bg-rose-950 p-4">{camera.error} Có thể bấm Bật camera để thử lại.</p>}
      <div className="grid items-start gap-6 lg:grid-cols-2">
        <section className="overflow-hidden rounded-2xl border border-slate-700 bg-slate-900">
          <video ref={camera.videoRef} autoPlay muted playsInline aria-label="Webcam xem trước" className="aspect-[4/3] w-full -scale-x-100 bg-black object-contain" />
          <div className="space-y-3 p-5">
            <p role="status">{camera.phase === "starting" ? "Đang xin quyền camera và tải AI…" : tracking}</p>
            <dl className="grid grid-cols-3 gap-3 text-sm text-slate-400">
              <div><dt>AI FPS</dt><dd className="w-fit rounded bg-white px-1 text-lg tabular-nums text-black">{camera.metrics.fps.toFixed(1)}</dd></div>
              <div><dt>Độ trễ frame</dt><dd className="w-fit rounded bg-white px-1 text-lg tabular-nums text-black">{camera.metrics.latency.toFixed(0)} ms</dd></div>
              <div><dt>Suy luận</dt><dd className="w-fit rounded bg-white px-1 text-lg tabular-nums text-black">{camera.frame?.inferenceMs.toFixed(0) ?? "—"} ms</dd></div>
            </dl>
            <p className="text-xs leading-relaxed text-slate-400">Preview hiển thị ảnh gương. Trái và phải trong dữ liệu là phía của người chơi. Camera tự tắt khi ẩn tab hoặc rời trang.</p>
          </div>
        </section>
        <section id="test-panel" role="tabpanel" aria-labelledby={"tab-" + tab.replace(" ", "-")} className="space-y-4">
          {tab === "Quiz Test" ? <QuizTestPanel quiz={quiz} recognition={{ result: recognition.result, history: recognition.history, clearHistory: recognition.clearHistory }}
            cameraRunning={running}
            onStart={() => { recognition.reset(); quiz.session.start(); }}
            onPause={() => { recognition.reset(); quiz.session.pause(); }}
            onResume={() => { recognition.reset(); quiz.session.resume(); }}
            onNext={() => { recognition.reset(); quiz.session.next(quiz.state.turnKey); }} /> : <>
            <p className="text-sm leading-relaxed text-slate-400">Thả lỏng rồi giữ một biểu cảm để xác nhận. Nhướng mày là nâng cả hai lông mày, miệng thả lỏng. Bạn có thể điều chỉnh tham số và thử lại. Trong Quiz Test, biểu cảm được gán ngẫu nhiên cho từng đáp án ở mỗi câu.</p>
            <RecognitionPanel result={recognition.result} history={recognition.history} clearHistory={recognition.clearHistory} />
            <RecognitionControls config={recognition.config} onChange={recognition.changeConfig} storageMessage={recognition.storageMessage} />
            <div className="grid gap-3 sm:grid-cols-2">{guides.map(([expression, ...names]) => <article key={expression} className="rounded-2xl border border-slate-700 bg-slate-900 p-4"><h2 className="mb-2 flex items-center gap-2 font-medium"><span aria-hidden="true" className="text-3xl leading-none">{EXPRESSION_EMOJIS[expression]}</span>{EXPRESSION_LABELS[expression]}</h2>{names.map(meter)}</article>)}</div>
            <details className="rounded-2xl border border-slate-700 p-4"><summary className="cursor-pointer">Raw Blendshapes ({Object.keys(scores).length}/52)</summary>
              <div className="mt-4 grid max-h-96 gap-x-5 overflow-auto sm:grid-cols-2">{Object.keys(scores).sort().map(meter)}</div>
            </details>
          </>}
        </section>
      </div>
    </div>
  </main>;
}
