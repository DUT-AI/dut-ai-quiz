// Compatibility exports: both game modes share one session/submission implementation.
export { createQuizGameSession as createMotionGameSession, EMPTY_GAME, gameErrorMessage } from "@/features/game/application/quiz-game-session";
export type { QuizGameState as MotionGameState, QuizGameSession as MotionGameSession } from "@/features/game/application/quiz-game-session";
