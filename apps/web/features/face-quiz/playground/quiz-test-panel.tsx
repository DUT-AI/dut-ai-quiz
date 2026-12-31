import { useState } from "react";
import { EXPRESSIONS, EXPRESSION_LABELS, EXPRESSION_EMOJIS } from "../config/recognition";
import type { useQuizTest } from "../hooks/use-quiz-test";
import { RecognitionPanel } from "./recognition-panel";

const button = "rounded-xl border border-slate-500 px-4 py-2 text-sm disabled:cursor-not-allowed disabled:opacity-50";
export function QuizTestPanel({ quiz, recognition, cameraRunning, onStart, onPause, onResume, onNext }: {
  quiz: ReturnType<typeof useQuizTest>;
  recognition: Parameters<typeof RecognitionPanel>[0];
  cameraRunning: boolean;
  onStart: () => void;
  onPause: () => void;
  onResume: () => void;
  onNext: () => void;
}) {
  const [debug, setDebug] = useState(false);
  const { state, question, questions } = quiz;
  const correct = state.answers.filter(answer => answer.correct).length;
  const last = state.answers[state.answers.length - 1];
  const feedback = state.phase === "feedback";
  const progress = (expression: typeof EXPRESSIONS[number]) =>
    state.phase === "answering" && !state.paused && recognition.result.candidate === expression ? recognition.result.progress : 0;
  return <div className="space-y-4 text-black">
    <div className="rounded-2xl border border-slate-300 bg-white p-5">
      <h2 className="text-xl font-semibold">Quiz Test</h2>
      <p className="mt-2 text-sm text-slate-600">8 câu hỏi mẫu, chấm điểm tại trình duyệt. Mỗi câu có 30 giây. Sau kết quả sẽ tự chuyển sau 2 giây. Biểu cảm được xáo cho từng câu, hãy làm theo hướng dẫn cạnh đáp án.</p>
      <div className="mt-4 flex flex-wrap gap-3">
        <button className={button} disabled={!cameraRunning} onClick={onStart}>{state.phase === "idle" ? "Bắt đầu Quiz Test" : "Chơi lại"}</button>
        {(state.phase === "answering" || feedback) && (state.paused
          ? <button className={button} disabled={!cameraRunning} onClick={onResume}>Tiếp tục</button>
          : <button className={button} onClick={onPause}>Tạm dừng</button>)}
        {feedback && <button className={button} disabled={state.paused} onClick={onNext}>
          {state.questionIndex + 1 === questions.length ? "Xem tổng kết" : "Câu tiếp theo"}
        </button>}
      </div>
      {!cameraRunning && <p className="mt-3 text-sm text-amber-800">Bật camera để bắt đầu hoặc tiếp tục. Nếu camera dừng, bài thử được tạm dừng.</p>}
    </div>
    {state.phase !== "idle" && state.phase !== "complete" && <section className="rounded-2xl border border-slate-300 bg-white p-5">
      <div className="mb-4 flex flex-wrap justify-between gap-2 text-sm">
        <span data-testid="quiz-question-number">Câu {state.questionIndex + 1}/{questions.length}</span>
        <span>Đúng {correct} · Sai/hết giờ {state.answers.length - correct}</span>
        <span role="timer" aria-label="Thời gian câu hỏi">{Math.ceil(state.remainingMs / 1000)} giây</span>
      </div>
      <h3 className="text-xl font-semibold">{question.text}</h3>
      <div className="mt-6 grid gap-4">{question.options.map((option, index) => {
        const expression = state.expressionOrder[index];
        const selected = feedback && last?.optionId === option.id;
        const isCorrect = feedback && option.id === question.correctOptionId;
        const active = state.phase === "answering" && !state.paused && recognition.result.candidate === expression;
        return <div key={option.id} data-testid={"quiz-option-" + expression} data-option-index={index} data-expression={expression}
          className={"relative rounded-xl border-2 p-4 " + (isCorrect ? "border-green-600 bg-green-50" : selected ? "border-red-600 bg-red-50" : active ? "border-cyan-600 bg-cyan-50" : "border-slate-200")}>
          <span role="img" aria-label={EXPRESSION_LABELS[expression]}
            title={EXPRESSION_LABELS[expression]}
            className="absolute -right-2 -top-3 inline-flex h-14 w-14 items-center justify-center rounded-full bg-amber-100 text-4xl leading-none shadow-md">
            {EXPRESSION_EMOJIS[expression]}
          </span>
          <p className="mt-1 pr-12 font-medium">{String.fromCharCode(65 + index)}. {option.text}</p>
          {isCorrect && <p className="mt-2 text-sm text-green-800">Đáp án đúng</p>}
          {selected && <p className="mt-1 text-sm">Bạn đã chọn</p>}
          <progress max={1} value={progress(expression)} aria-label={"Giữ đáp án " + String.fromCharCode(65 + index)} className="mt-2 h-2 w-full accent-cyan-600" />
        </div>;
      })}</div>
      <p className="mt-4 text-sm" aria-live="polite" data-testid="quiz-feedback">
        {state.paused ? "Đã tạm dừng. Bấm Tiếp tục rồi thả lỏng khuôn mặt." : feedback
          ? last?.optionId === null ? "Đã hết giờ. Câu này được tính là sai." : last?.correct ? "Chính xác! +1 điểm." : "Chưa chính xác. Hãy xem đáp án đúng."
          : recognition.result.reason}
      </p>
    </section>}
    {state.phase === "complete" && <section className="rounded-2xl border border-slate-300 bg-white p-5">
      <h3 className="text-xl font-semibold">Tổng kết Quiz Test</h3>
      <p className="my-3 text-lg">Điểm {correct}/{questions.length} · Đúng {correct} · Sai/hết giờ {state.answers.length - correct}</p>
      <ol className="space-y-3 text-sm">{state.answers.map((answer, index) => {
        const item = questions[index];
        const selected = item.options.find(option => option.id === answer.optionId);
        const expected = item.options.find(option => option.id === item.correctOptionId);
        return <li key={answer.questionId}><p>{index + 1}. {item.text}</p>
          <p className="text-slate-600">Bạn chọn {selected?.text ?? "hết giờ"}{answer.expression && <> bằng <span role="img" aria-label={EXPRESSION_LABELS[answer.expression]} title={EXPRESSION_LABELS[answer.expression]}>{EXPRESSION_EMOJIS[answer.expression]}</span></>} · Đáp án {expected?.text} · {(answer.elapsedMs / 1000).toFixed(1)} giây</p></li>;
      })}</ol>
    </section>}
    <button className={button + " bg-white"} onClick={() => setDebug(value => !value)}>{debug ? "Ẩn Debug Panel" : "Hiện Debug Panel"}</button>
    {debug && <RecognitionPanel {...recognition} />}
  </div>;
}
