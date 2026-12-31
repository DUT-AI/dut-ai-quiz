export interface TestQuestion {
  id: string;
  text: string;
  options: readonly { id: string; text: string }[];
  correctOptionId: string;
}
