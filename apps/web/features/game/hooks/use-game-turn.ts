import { useReducer, useState, useCallback, useEffect, useRef } from "react";
import { toast } from "sonner";

import { getErrorMessage } from "@/lib/api";
import { usePatchGameAnswer, useActiveGameSession } from "../queries";
import { type BossStatus, type GameQuestion, type ItemType, getBossName } from "../types";
import { type UseGameSessionReturn } from "./use-game-session";
import {
  gameTurnReducer,
  initialGameTurnState,
  type GameTurnStatus,
} from "./game-turn-reducer";

export interface UseGameTurnProps {
  session: UseGameSessionReturn;
  lessonSlug: string;
}

export function useGameTurn({ session, lessonSlug }: UseGameTurnProps) {
  const patchAnswerMutation = usePatchGameAnswer();
  const { refetch: refetchActiveSession } = useActiveGameSession(lessonSlug, { enabled: false });

  // Finite State Machine cho vòng đời của 1 Turn
  const [turnState, dispatch] = useReducer(gameTurnReducer, initialGameTurnState);

  // Animation / Visual states
  const [bossStatus, setBossStatus] = useState<BossStatus>("idle");
  const [screenShake, setScreenShake] = useState(false);

  const {
    sessionId,
    currentQuestion,
    currentIdx,
    questions,
    stage,
    isBossMode,
    gamification,
    setBossHp,
    setBossMaxHp,
    setStageProgress,
    setCurrentIdx,
    setQuestions,
    setGamification,
    setIsBossMode,
    setShowBossWarning,
    setGameResult,
    setScreen,
  } = session;

  // Đảm bảo turn state luôn đồng bộ và reset về QUESTION_ACTIVE khi bắt đầu session mới hoặc đổi câu hỏi
  const prevSessionIdRef = useRef<string | null>(null);
  const prevQuestionIdRef = useRef<string | null>(null);

  useEffect(() => {
    const currentQId = currentQuestion?.id || null;
    const isNewSession = Boolean(sessionId && sessionId !== prevSessionIdRef.current);
    const isNewQuestion = Boolean(currentQId && currentQId !== prevQuestionIdRef.current);

    if (isNewSession || isNewQuestion) {
      prevSessionIdRef.current = sessionId;
      prevQuestionIdRef.current = currentQId;
      dispatch({ type: "RESET_FOR_NEXT_QUESTION" });
      setBossStatus("idle");
      setScreenShake(false);
    }
  }, [sessionId, currentQuestion?.id]);

  const submitAnswer = useCallback(
    (params: {
      optionId: string;
      timeResponse: number;
      activeBuffs?: Partial<Record<ItemType, boolean>>;
      shieldActive?: boolean;
      doubleActive?: boolean;
      onResetBuffs?: () => void;
    }) => {
      // BẢO VỆ CẤP ĐỘ STATE MACHINE: Chỉ nhận lệnh submit khi đang ở QUESTION_ACTIVE
      if (turnState.status !== "QUESTION_ACTIVE" || !currentQuestion) {
        return;
      }

      const {
        optionId,
        timeResponse,
        activeBuffs,
        shieldActive = false,
        doubleActive = false,
        onResetBuffs,
      } = params;

      const isShieldActive = Boolean(activeBuffs?.shield ?? shieldActive);
      const isDoubleActive = Boolean(activeBuffs?.double ?? doubleActive);

      dispatch({ type: "START_SUBMIT", optionId });

      patchAnswerMutation.mutate(
        {
          session_id: sessionId,
          question_id: currentQuestion.id,
          option_id: optionId,
          time_response: timeResponse,
          activate_shield: isShieldActive,
          activate_double_points: isDoubleActive,
        },
        {
          onSuccess: (data) => {
            dispatch({ type: "SUBMIT_SUCCESS", result: data });

            setGamification(data.updated_gamification);

            if (data.is_correct) {
              toast.success("Chính xác! Bạn nhận được vàng thưởng.");
              setBossStatus("damage");

              if (isBossMode) {
                setBossHp(0);
                setTimeout(() => setBossStatus("defeat"), 350);
                setTimeout(() => toast.success(`Đã tiêu diệt ${getBossName(stage)}! HP +2 mạng.`), 800);
              }

              setStageProgress((prev) => {
                const copy = [...prev];
                copy[currentIdx] = "correct";
                return copy;
              });
            } else {
              setScreenShake(true);
              setTimeout(() => setScreenShake(false), 500);

              setBossStatus("attack");
              setTimeout(() => setBossStatus("idle"), 1000);

              if (shieldActive) {
                toast.info("Khiên hộ mệnh vỡ tan! Bảo toàn sinh mệnh.");
              } else {
                toast.error(isBossMode ? "Sai rồi! Boss tấn công làm mất 2 mạng." : "Chọn sai rồi! Mất 1 mạng.");
              }

              setStageProgress((prev) => {
                const copy = [...prev];
                copy[currentIdx] = "incorrect";
                return copy;
              });
            }

            if (data.is_game_over) {
              setTimeout(() => {
                setGameResult(data.updated_gamification.lives <= 0 ? "defeat" : "victory");
                setScreen("result");
              }, 1200);
            }

            if (onResetBuffs) {
              onResetBuffs();
            }

            // Nạp trước câu hỏi kế tiếp vào state questions
            if (data.next_question) {
              const nextQ = data.next_question;
              const nextIdx = data.updated_gamification.last_question_index;
              setQuestions((prev) => {
                const copy = [...prev];
                if (nextIdx < copy.length) {
                  copy[nextIdx] = {
                    ...copy[nextIdx],
                    ...nextQ,
                  };
                }
                return copy;
              });
            }
          },
          onError: (err: unknown) => {
            const errorMsg = getErrorMessage(err, "Lỗi nộp câu trả lời!");
            dispatch({ type: "SUBMIT_FAILURE", error: errorMsg });
            toast.error(errorMsg);
          },
        }
      );
    },
    [
      turnState.status,
      currentQuestion,
      patchAnswerMutation,
      sessionId,
      setGamification,
      isBossMode,
      stage,
      currentIdx,
      setBossHp,
      setStageProgress,
      setGameResult,
      setScreen,
      setQuestions,
    ]
  );

  const nextQuestion = useCallback(
    (onQuestionActivated?: () => void) => {
      if (turnState.status !== "TURN_RESULT" || !gamification) return;

      dispatch({ type: "START_TRANSITION" });

      const nextIdx = gamification.last_question_index;
      if (nextIdx >= questions.length || gamification.lives <= 0) {
        setGameResult(gamification.lives <= 0 ? "defeat" : "victory");
        setScreen("result");
        return;
      }

      const activateNextQuestion = (nextQ: GameQuestion | null | undefined) => {
        if (nextQ) {
          if (currentQuestion && nextQ.tier > currentQuestion.tier) {
            toast.info(`ẢI TẦNG THỨ ${nextQ.tier}: MỨC ĐỘ ${nextQ.tier === 2 ? "TRUNG BÌNH" : "KHÓ"}`);
          }

          if (nextQ.is_boss) {
            setIsBossMode(true);
            setBossHp(5);
            setBossMaxHp(5);
            setBossStatus("idle");
            setShowBossWarning(true);
          } else {
            setIsBossMode(false);
            setBossHp(0);
          }
        }

        setCurrentIdx(nextIdx);
        if (onQuestionActivated) {
          onQuestionActivated();
        }
        dispatch({ type: "RESET_FOR_NEXT_QUESTION" });
      };

      const existingNextQ = questions[nextIdx];
      // Nếu câu tiếp theo đã được nạp sẵn từ response của PATCH /answers
      if (existingNextQ && existingNextQ.content && existingNextQ.options && existingNextQ.options.length > 0) {
        activateNextQuestion(existingNextQ);
        // Đồng bộ background ngầm không chặn UI
        void refetchActiveSession();
        return;
      }

      // Dự phòng: Lấy câu tiếp theo từ active session nếu chưa có sẵn trong memory
      refetchActiveSession().then(({ data: updatedSession }) => {
        const nextQ = updatedSession?.current_question;
        if (nextQ && nextQ.content) {
          setQuestions((prevQuestions) => {
            const nextList = [...prevQuestions];
            nextList[nextIdx] = nextQ;
            return nextList;
          });
          activateNextQuestion(nextQ);
        } else {
          dispatch({ type: "RESET_FOR_NEXT_QUESTION" });
        }
      });
    },
    [
      turnState.status,
      gamification,
      questions,
      currentQuestion,
      setGameResult,
      setScreen,
      setCurrentIdx,
      setIsBossMode,
      setBossHp,
      setBossMaxHp,
      setShowBossWarning,
      refetchActiveSession,
      setQuestions,
    ]
  );

  return {
    status: turnState.status as GameTurnStatus,
    selectedOptionId: turnState.selectedOptionId,
    isSelectedCorrect: turnState.isSelectedCorrect,
    correctOptionId: turnState.correctOptionId,
    bossStatus,
    screenShake,
    submitAnswer,
    nextQuestion,
    setBossStatus,
  };
}

export type UseGameTurnReturn = ReturnType<typeof useGameTurn>;
