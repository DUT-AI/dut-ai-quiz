import type { ActionId } from "../contracts";

export interface MotionOptionView { id: string; label: string; action: ActionId; instruction: string }
export interface MotionQuestionView { id: string; title: string; options: readonly MotionOptionView[] }
