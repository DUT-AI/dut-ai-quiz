"use client";

import { useFruitDemo } from "../hooks/use-fruit-demo";
import { FruitSlashPlayer } from "./fruit-slash-game";

export function FruitSlashDemo() {
  const quiz = useFruitDemo();
  return <FruitSlashPlayer quiz={quiz} lessonName="Chơi thử · 3 câu hỏi mẫu" demo />;
}
