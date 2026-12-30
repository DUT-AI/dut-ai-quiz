import type { GameSession, GamificationAnswerPatchIn, GamificationAnswerResult } from "@/features/game/types";

/** Business operations use the project's generated API contracts. */
export interface QuizGameGateway {
  active(lessonSlug: string): Promise<GameSession | null>;
  session(id: string): Promise<GameSession>;
  start(lessonSlug: string): Promise<GameSession>;
  answer(id: string, body: GamificationAnswerPatchIn): Promise<GamificationAnswerResult>;
}
