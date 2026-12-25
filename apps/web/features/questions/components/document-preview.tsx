"use client";

import { useState } from "react";
import Link from "next/link";
import { v4 as uuidv4 } from "uuid";
import { useQueryClient } from "@tanstack/react-query";
import { apiPost, getErrorMessage } from "@/lib/api";
import type { PoolType } from "../types";
import { FileUp, Loader2 } from "lucide-react";
import { z } from "zod";
import { Button } from "@/components/ui/button";
import { PoolTypeSelector } from "./pool-type-selector";

const resultSchema = z.object({
  questions: z.array(z.object({
    question: z.string(),
    options: z.array(z.object({ label: z.string(), text: z.string() })),
    answer: z.string().nullable(),
    solution: z.string().nullish(),
  })),
});

export function DocumentPreview({
  lessonId,
  initialPoolType = "PRACTICE",
}: {
  lessonId?: string;
  initialPoolType?: PoolType;
}) {
  const queryClient = useQueryClient();
  const [poolType, setPoolType] = useState<PoolType>(initialPoolType);
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<z.infer<typeof resultSchema> | null>(null);
  const [sessionId, setSessionId] = useState("");
  const [queued, setQueued] = useState(false);

  function choose(next?: File) {
    if (!next || busy) return;
    setResult(null);
    setQueued(false);
    setSessionId(uuidv4());
    const valid = /\.(pdf|docx|png|jpe?g)$/i.test(next.name) && next.size > 0 && next.size <= 10 * 1024 * 1024;
    setFile(valid ? next : null);
    setError(valid ? "" : "Hãy chọn tệp PDF, DOCX, PNG hoặc JPEG có nội dung, tối đa 10 MiB.");
  }

  async function extract() {
    if (!file || busy || queued) return;
    setBusy(true);
    setError("");
    try {
      let extracted = result;
      if (!extracted) {
        const type = file.name.slice(file.name.lastIndexOf(".")).toLowerCase();
        const response = await fetch("/teacher/questions/import/extract?type=" + encodeURIComponent(type), {
          method: "POST", headers: { "X-Quiz-Upload": "1" }, body: file,
        });
        if (response.redirected) throw new Error("Phiên đăng nhập đã hết hạn.");
        const data = await response.json().catch(() => null);
        if (!response.ok) throw new Error(data?.error || `Không thể trích xuất (HTTP ${response.status}).`);
        const parsed = resultSchema.safeParse(data);
        if (!parsed.success) throw new Error("Dịch vụ trả về kết quả không đúng định dạng.");
        extracted = parsed.data;
        setResult(extracted);
      }
      if (!extracted.questions.length) {
        setResult(null);
        setError("Không tìm thấy câu trắc nghiệm trong tài liệu.");
        return;
      }
      await apiPost("/api/v1/questions/document-drafts", {
        import_session_id: sessionId,
        file_name: file.name,
        lesson_id: lessonId || null,
        pool_type: poolType,
        questions: extracted.questions.map(q => ({
          content: q.question,
          solution: q.solution ?? null,
          options: q.options.map(o => ({ id: o.label, text: o.text, is_correct: o.label === q.answer })),
        })),
      });
      setQueued(true);
      void queryClient.invalidateQueries({ queryKey: ["questions"] });
    } catch (err) {
      setError(err instanceof TypeError ? "Mất kết nối với web Quiz. Hãy kiểm tra mạng và thử lại."
        : getErrorMessage(err, "Không thể xử lý tài liệu."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
      <div className="lg:col-span-2">
        <PoolTypeSelector
          label="Nhập vào"
          value={poolType}
          onChange={setPoolType}
          disabled={busy || result !== null}
        />
      </div>
      <section className="space-y-4 rounded-3xl border border-gray-200 bg-white p-6 dark:border-white/10 dark:bg-navy-blue">
        <h2 className="text-xl font-bold">Tài liệu nguồn</h2>
        <label className="flex cursor-pointer flex-col items-center gap-3 rounded-2xl border-2 border-dashed border-primary/30 bg-primary/5 px-3 py-6 text-center focus-within:ring-2 focus-within:ring-primary"
          onDragOver={e => e.preventDefault()} onDrop={e => { e.preventDefault(); choose(e.dataTransfer.files[0]); }}>
          <FileUp className="size-6 text-primary" aria-hidden />
          <span className="break-all font-semibold">{file?.name || "Chọn hoặc kéo thả tài liệu"}</span>
          <span className="text-xs text-gray-navy dark:text-slate-300">PDF, DOCX, PNG, JPEG · Tối đa 10 MiB</span>
          <input type="file" aria-label="Chọn tài liệu" className="sr-only" accept=".pdf,.docx,.png,.jpg,.jpeg"
            disabled={busy} onChange={e => choose(e.target.files?.[0])} />
        </label>
        {queued ? (
          <Button asChild className="h-11 w-full font-semibold">
            <Link href={`/teacher/questions/review?import_session_id=${sessionId}`}>Mở hàng đợi duyệt</Link>
          </Button>
        ) : (
          <Button type="button" className="h-11 w-full font-semibold" disabled={!file || busy} onClick={extract}>
            {busy && <Loader2 className="mr-2 size-4 animate-spin" aria-hidden />}
            {busy ? (result ? "Đang lưu bản nháp…" : "Đang trích xuất…") : result?.questions.length ? "Thử lưu lại" : "Trích xuất"}
          </Button>
        )}
        {error && <p role="alert" className="text-sm text-red-600 dark:text-red-400">{error}</p>}
      </section>
      <section aria-busy={busy} className="space-y-4 rounded-3xl border border-gray-200 bg-white p-6 dark:border-white/10 dark:bg-navy-blue">
        <h2 className="text-xl font-bold">Kết quả trích xuất</h2>
        <p role="status" className="text-sm text-gray-navy dark:text-slate-300">
          {queued ? `Đã đưa ${result?.questions.length} câu vào hàng đợi duyệt.`
            : busy ? (result ? "Đang đưa câu hỏi vào hàng đợi…" : "Đang chờ Gemini đọc tài liệu…")
            : !result ? "Câu hỏi sẽ được lưu dưới dạng bản nháp để bạn duyệt."
            : "Chưa lưu được bản nháp. Bạn có thể thử lưu lại."}
        </p>
        {result?.questions.map((q, i) => (
          <article key={i} className="space-y-2 border-t border-gray-100 pt-4 dark:border-white/10">
            <h3 className="whitespace-pre-wrap break-words font-bold">{i + 1}. {q.question}</h3>
            <ul className="space-y-1">{q.options.map(o => (
              <li key={o.label} className={o.label === q.answer ? "whitespace-pre-wrap break-words font-semibold text-emerald-700 dark:text-emerald-400" : "whitespace-pre-wrap break-words"}>
                {o.label}. {o.text}
              </li>
            ))}</ul>
            <p className="text-sm font-semibold">{q.answer ? `Đáp án: ${q.answer}` : "Chưa xác định được đáp án"}</p>
            {q.solution && (
              <p className="whitespace-pre-wrap break-words text-sm leading-relaxed">
                <strong>Giải thích</strong>{"\n"}{q.solution}
              </p>
            )}
          </article>
        ))}
      </section>
    </div>
  );
}
