import { notFound } from "next/navigation";
import { FacePlayground } from "@/features/face-quiz/playground/face-playground";

export default function FaceQuizPage() {
  if (process.env.NODE_ENV !== "development") notFound();
  return <FacePlayground />;
}
