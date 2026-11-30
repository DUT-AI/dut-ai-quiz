import { MotionLessonPicker } from "@/features/motion-quiz/components/motion-lesson-picker";

export default function MotionPreviewPage() {
  return (
    <div className="mx-auto w-full max-w-7xl space-y-6 pb-10">
      <p className="text-sm text-muted-foreground">Game vui · Chọn bài học để chơi quiz bằng chuyển động.</p>
      <MotionLessonPicker />
    </div>
  );
}
