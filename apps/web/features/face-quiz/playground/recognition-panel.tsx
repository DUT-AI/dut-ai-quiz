import type { RecognitionResult } from "../application/face-controller";
import { EXPRESSIONS, EXPRESSION_LABELS, EXPRESSION_EMOJIS, type Expression } from "../config/recognition";

export function RecognitionPanel({ result, history, clearHistory }: {
  result: RecognitionResult;
  history: { id: number; expression: Expression; time: string }[];
  clearHistory: () => void;
}) {
  return <div className="space-y-4">
    <div className="rounded-2xl border border-cyan-900 bg-slate-900 p-4">
      <h2 className="flex items-center gap-3 text-lg font-medium">
        {result.candidate && <span aria-hidden="true" className="text-4xl leading-none">{EXPRESSION_EMOJIS[result.candidate]}</span>}
        {result.candidate ? EXPRESSION_LABELS[result.candidate] : "Chưa chọn biểu cảm"}
      </h2>
      <p className="my-2 text-sm text-slate-300" aria-live="polite">{result.reason}</p>
      <progress aria-label="Tiến độ giữ biểu cảm" max={1} value={result.progress} className="h-4 w-full accent-cyan-400" />
      <p className="ml-auto w-fit rounded bg-white px-1 text-right text-xs text-black">{Math.round(result.progress * 100)}%</p>
      <div className="mt-3 grid gap-3 sm:grid-cols-2">{EXPRESSIONS.map(name => <div key={name}>
        <div className="flex items-center justify-between gap-2 text-xs"><span className="inline-flex items-center gap-2"><span aria-hidden="true" className="text-2xl leading-none">{EXPRESSION_EMOJIS[name]}</span>{EXPRESSION_LABELS[name]}</span><span className="rounded bg-white px-1 tabular-nums text-black">{result.scores[name].toFixed(3)}</span></div>
        <meter aria-label={"Điểm " + name} min={0} max={1} value={result.scores[name]} className="w-full accent-cyan-400" />
      </div>)}</div>
      <p className="mt-3 text-xs text-slate-400">Điểm thể hiện độ khớp của quy tắc. Sau mỗi xác nhận, thả lỏng để thử tiếp.</p>
    </div>
    <details className="rounded-2xl border border-slate-700 p-4" open>
      <summary className="cursor-pointer">Lịch sử xác nhận ({history.length}/20)</summary>
      <button onClick={clearHistory} className="my-3 rounded border border-slate-600 px-3 py-1 text-xs">Xóa lịch sử</button>
      <ol className="max-h-48 space-y-2 overflow-auto text-sm">{history.map(entry =>
        <li key={entry.id}>{entry.time} — <span aria-hidden="true" className="align-middle text-xl">{EXPRESSION_EMOJIS[entry.expression]}</span> {EXPRESSION_LABELS[entry.expression]}</li>)}</ol>
    </details>
  </div>;
}
