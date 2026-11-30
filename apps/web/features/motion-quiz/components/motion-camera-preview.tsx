"use client";

import { useRef } from "react";
import { Camera, CameraOff, Loader2, ScanLine, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import type { MotionCameraBinding } from "../hooks/use-motion-camera";
import type { MotionOptionView } from "../presentation/question-view";
import { ACTION_GUIDES } from "../presentation/action-guides";
import { PoseIllustration } from "./pose-illustration";
import { SkeletonOverlay } from "./skeleton-overlay";

const EMPTY_LANDMARKS = Object.freeze([]);

export function MotionCameraPreview({ option, camera, compact = false, onStart, canStart = true }: {
  option: MotionOptionView | null;
  camera: MotionCameraBinding;
  compact?: boolean;
  onStart: (video: HTMLVideoElement) => void;
  canStart?: boolean;
}) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const running = camera.phase === "running";
  const starting = camera.phase === "starting";
  const tracking = camera.frame?.trackingStatus === "tracking";
  const detected = camera.frame?.detectedAction;
  const status = starting ? "Đang khởi động" : running ? (!camera.frame ? "Đang phân tích" : tracking ? "Đã thấy người" : "Đang tìm người") : "Camera đang tắt";

  return (
    <section aria-label="Khung camera bắt chuyển động" className="flex flex-col overflow-hidden rounded-3xl border border-border bg-card shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border px-5 py-4">
        <div className="flex items-center gap-2 text-sm font-bold"><ScanLine className="size-4 text-primary" />Camera chuyển động</div>
        <span role="status" className="flex items-center gap-1.5 text-xs text-muted-foreground">
          {starting ? <Loader2 className="size-3.5 animate-spin" /> : running ? <Camera className="size-3.5 text-primary" /> : <CameraOff className="size-3.5" />}{status}
        </span>
      </div>
      <div className={cn(
        "relative flex flex-1 flex-col items-center justify-center overflow-hidden bg-[#102b27] px-5 text-white",
        compact ? "min-h-[300px] py-5 md:min-h-[280px]" : "min-h-[350px] py-8 sm:min-h-[420px]",
      )}>
        <div className="pointer-events-none absolute inset-0 opacity-[0.07]" style={{ backgroundImage: "linear-gradient(#a7f3d0 1px, transparent 1px), linear-gradient(90deg, #a7f3d0 1px, transparent 1px)", backgroundSize: "32px 32px" }} />
        <video ref={videoRef} muted playsInline aria-label="Hình ảnh camera trực tiếp" className={cn("absolute inset-0 h-full w-full -scale-x-100 object-contain", !running && "invisible")} />
        <SkeletonOverlay landmarks={camera.frame?.landmarks ?? EMPTY_LANDMARKS} trackingStatus={camera.frame?.trackingStatus ?? "unavailable"} mirrored sourceWidth={camera.sourceWidth} sourceHeight={camera.sourceHeight} fit="contain" label="Khung xương nhận diện trực tiếp" />
        <div className="absolute left-4 top-4 z-10 rounded-full border border-white/15 bg-black/30 px-3 py-1 text-xs tracking-wide text-emerald-100">{running ? "CAMERA TRỰC TIẾP" : "CAMERA AI"}</div>
        {!running && <>
          <div className={cn("relative mt-5 flex shrink-0 items-center justify-center", compact ? "h-40 w-32 lg:h-48 lg:w-40" : "h-64 w-52 sm:h-72 sm:w-60")}>
            <span className="absolute left-0 top-0 size-8 rounded-tl-2xl border-l-2 border-t-2 border-emerald-300/60" />
            <span className="absolute right-0 top-0 size-8 rounded-tr-2xl border-r-2 border-t-2 border-emerald-300/60" />
            <span className="absolute bottom-0 left-0 size-8 rounded-bl-2xl border-b-2 border-l-2 border-emerald-300/60" />
            <span className="absolute bottom-0 right-0 size-8 rounded-br-2xl border-b-2 border-r-2 border-emerald-300/60" />
            {starting ? <Loader2 className="size-12 animate-spin text-emerald-200" /> : <PoseIllustration action={option?.action} className="relative h-full w-full text-emerald-200/60" />}
          </div>
          <p className="relative mt-4 text-center text-lg font-bold">{starting ? "Đang tải model và mở camera…" : option?.instruction ?? "Đứng vào khung hình, sẵn sàng khám phá!"}</p>
          <p className="relative mt-2 max-w-xs text-center text-sm leading-relaxed text-emerald-100/70">{compact ? "Giữ đầu, tay và hông trong khung hình." : "Nhấn Play để mở màn chơi và bật camera."}</p>
        </>}
        {running && <p className="absolute bottom-3 left-3 right-3 rounded-xl bg-black/60 px-3 py-2 text-center text-sm text-white" role="status">
          {!tracking ? "Lùi ra xa để đầu, tay và hông nằm trong khung hình." : detected ? `Động tác: ${ACTION_GUIDES[detected].name}` : "Đã nhận diện cơ thể. Hãy làm động tác cạnh đáp án."}
        </p>}
      </div>
      <div className="space-y-3 bg-primary/5 px-5 py-4">
        {compact && <div className="flex flex-wrap items-center gap-2">
          {running || starting ? <Button variant="outline" onClick={camera.close} className="h-10 gap-2 rounded-xl px-4"><CameraOff className="size-4" />{starting ? "Hủy khởi động" : "Tắt camera"}</Button> : <Button disabled={!canStart} onClick={() => { if (videoRef.current) onStart(videoRef.current); }} className="h-10 gap-2 rounded-xl px-4"><Camera className="size-4" />{camera.phase === "error" ? "Thử lại camera" : "Bật camera"}</Button>}
        </div>}
        {camera.error && <p role="alert" className="text-sm leading-relaxed text-destructive">{camera.error}</p>}
        <div className="flex items-start gap-3">
          <Sparkles className="mt-0.5 size-4 shrink-0 text-primary" />
          <p className="text-sm leading-relaxed text-muted-foreground">Giữ động tác trong <strong className="text-foreground">1,5 giây</strong> để xác nhận. Trái/phải tính theo cơ thể bạn. Hình ảnh được xử lý trên trình duyệt.</p>
        </div>
      </div>
    </section>
  );
}
