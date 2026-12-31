"use client";

import { useEffect, useRef, useState } from "react";
import { defaultConfig, EXPRESSIONS, EXPRESSION_LABELS, EXPRESSION_EMOJIS, type RecognitionConfig } from "../config/recognition";
import { MAX_CONFIG_BYTES, parseConfig, serializeConfig } from "../config/config-file";

const weightLabels: Record<keyof RecognitionConfig["weights"], string> = {
  smile: "Cười — khóe miệng", cheek: "Cười — má", puckerPenalty: "Cười — trừ chu môi",
  jaw: "Há miệng — hàm", funnel: "Há miệng — miệng O", smilePenalty: "Há miệng — trừ cười",
  innerBrow: "Nhướng mày — tỉ trọng phần trong",
};
export function RecognitionControls({ config, onChange, storageMessage }: {
  config: RecognitionConfig; onChange: (config: RecognitionConfig) => void; storageMessage: string;
}) {
  const [error, setError] = useState("");
  const [fileMessage, setFileMessage] = useState("");
  const revision = useRef(0);
  const fileInput = useRef<HTMLInputElement>(null);
  useEffect(() => () => { revision.current++; }, []);
  function apply(next: RecognitionConfig) {
    revision.current++;
    onChange(next);
    setError("");
    setFileMessage("");
  }
  async function importFile(file: File) {
    const request = ++revision.current;
    setError("");
    setFileMessage("Đang đọc tệp cấu hình…");
    try {
      if (file.size > MAX_CONFIG_BYTES) throw new Error("Tệp cấu hình vượt quá 64 KB.");
      const text = await file.text();
      if (request !== revision.current) return;
      onChange(parseConfig(text));
      setFileMessage("Đã nhập cấu hình. Hãy thả lỏng trước khi thử lại.");
    } catch (cause) {
      if (request !== revision.current) return;
      setFileMessage("");
      setError(cause instanceof Error ? cause.message : "Không đọc được tệp cấu hình.");
    }
  }
  function exportFile() {
    try {
      const url = URL.createObjectURL(new Blob([serializeConfig(config)], { type: "application/json" }));
      const link = document.createElement("a");
      link.href = url;
      link.download = "face-quiz-recognition-v1.json";
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      setError("");
      setFileMessage("Đã tạo tệp JSON của cấu hình hiện tại.");
    } catch { setError("Không xuất được cấu hình. Hãy thử lại."); }
  }
  function change(update: (next: RecognitionConfig) => void) {
    const next = structuredClone(config);
    update(next);
    try { apply(next); }
    catch (cause) { setError(cause instanceof Error ? cause.message : "Cấu hình không hợp lệ."); }
  }
  function input(label: string, value: number, min: number, max: number, step: number, update: (next: RecognitionConfig, value: number) => void) {
    return <label key={label} className="flex items-center justify-between gap-3 py-2 text-sm">
      <span>{label}</span>
      <input type="number" aria-label={label} value={value} min={min} max={max} step={step}
        onChange={event => change(next => update(next, event.target.valueAsNumber))}
        className="w-24 rounded border border-slate-600 bg-white p-2 text-black" />
    </label>;
  }
  return <details className="rounded-2xl border border-slate-700 p-4" open>
    <summary className="cursor-pointer font-medium">Cấu hình nhận diện</summary>
    <p className="my-3 text-xs text-slate-400">Mỗi thay đổi sẽ hủy tiến độ và yêu cầu thả lỏng. Cấu hình dùng chung cho hai tab và tự lưu trên trình duyệt này.</p>
    <p className="my-3 text-sm" aria-live="polite">{storageMessage}</p>
    <div className="my-3 flex flex-wrap gap-3">
      <button className="rounded-xl border border-slate-600 px-4 py-2 text-sm" onClick={exportFile}>Xuất cấu hình JSON</button>
      <button className="rounded-xl border border-slate-600 px-4 py-2 text-sm" onClick={() => fileInput.current?.click()}>Nhập cấu hình JSON</button>
      <input ref={fileInput} type="file" accept=".json,application/json" aria-label="Tệp cấu hình JSON" className="sr-only" onChange={event => {
        const file = event.target.files?.[0];
        event.target.value = "";
        if (file) void importFile(file);
      }} />
    </div>
    {fileMessage && <p className="my-2 text-sm" aria-live="polite">{fileMessage}</p>}
    {error && <p role="alert" className="text-sm text-rose-300">{error}</p>}
    <div className="grid gap-4 sm:grid-cols-2">{EXPRESSIONS.map(name => <fieldset key={name} className="rounded-xl border border-slate-800 p-3">
      <legend className="text-sm text-cyan-300"><span aria-hidden="true" className="mr-2 align-middle text-2xl">{EXPRESSION_EMOJIS[name]}</span>{EXPRESSION_LABELS[name]}</legend>
      {input("Ngưỡng vào " + name, config.thresholds[name].enter, .01, .99, .01, (next, value) => { next.thresholds[name].enter = value; })}
      {input("Ngưỡng ra " + name, config.thresholds[name].release, 0, .98, .01, (next, value) => { next.thresholds[name].release = value; })}
      {input("Giữ (ms) " + name, config.thresholds[name].holdMs, 100, 5000, 50, (next, value) => { next.thresholds[name].holdMs = value; })}
    </fieldset>)}</div>
    {input("EMA alpha tại 30 FPS", config.alpha, .01, 1, .01, (next, value) => { next.alpha = value; })}
    {input("Chênh lệch điểm", config.margin, 0, 1, .01, (next, value) => { next.margin = value; })}
    {input("Thả lỏng (ms)", config.neutralMs, 100, 5000, 50, (next, value) => { next.neutralMs = value; })}
    {input("Gián đoạn tối đa (ms)", config.maxGapMs, 50, 1000, 10, (next, value) => { next.maxGapMs = value; })}
    <details><summary className="cursor-pointer py-3 text-sm">Trọng số tính điểm</summary>
      {(Object.keys(weightLabels) as (keyof RecognitionConfig["weights"])[]).map(name =>
        input(weightLabels[name], config.weights[name], 0, 1, .01, (next, value) => { next.weights[name] = value; }))}
    </details>
    <button className="mt-3 rounded-xl border border-slate-600 px-4 py-2 text-sm" onClick={() => apply(defaultConfig())}>Khôi phục mặc định</button>
  </details>;
}
