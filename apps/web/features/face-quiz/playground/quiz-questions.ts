import type { TestQuestion } from "../contracts/quiz-test";

// Each displayed position is correct twice so all four gestures can be tested.
export const QUIZ_QUESTIONS: readonly TestQuestion[] = [
  { id: "q1", text: "Một phút có bao nhiêu giây?", options: [
    { id: "q1-a", text: "60" }, { id: "q1-b", text: "30" }, { id: "q1-c", text: "100" }, { id: "q1-d", text: "24" },
  ], correctOptionId: "q1-a" },
  { id: "q2", text: "Kết quả của 7 × 8 là bao nhiêu?", options: [
    { id: "q2-a", text: "48" }, { id: "q2-b", text: "56" }, { id: "q2-c", text: "64" }, { id: "q2-d", text: "54" },
  ], correctOptionId: "q2-b" },
  { id: "q3", text: "Hình tam giác có bao nhiêu cạnh?", options: [
    { id: "q3-a", text: "1" }, { id: "q3-b", text: "2" }, { id: "q3-c", text: "3" }, { id: "q3-d", text: "4" },
  ], correctOptionId: "q3-c" },
  { id: "q4", text: "Số nào sau đây là số chẵn?", options: [
    { id: "q4-a", text: "3" }, { id: "q4-b", text: "5" }, { id: "q4-c", text: "7" }, { id: "q4-d", text: "8" },
  ], correctOptionId: "q4-d" },
  { id: "q5", text: "Một mét bằng bao nhiêu centimét?", options: [
    { id: "q5-a", text: "100" }, { id: "q5-b", text: "10" }, { id: "q5-c", text: "1.000" }, { id: "q5-d", text: "60" },
  ], correctOptionId: "q5-a" },
  { id: "q6", text: "Từ nào là tên một màu sắc?", options: [
    { id: "q6-a", text: "Bàn" }, { id: "q6-b", text: "Xanh" }, { id: "q6-c", text: "Sách" }, { id: "q6-d", text: "Bút" },
  ], correctOptionId: "q6-b" },
  { id: "q7", text: "Một tuần có bao nhiêu ngày?", options: [
    { id: "q7-a", text: "5" }, { id: "q7-b", text: "6" }, { id: "q7-c", text: "7" }, { id: "q7-d", text: "8" },
  ], correctOptionId: "q7-c" },
  { id: "q8", text: "Kết quả của 100 − 25 là bao nhiêu?", options: [
    { id: "q8-a", text: "25" }, { id: "q8-b", text: "50" }, { id: "q8-c", text: "65" }, { id: "q8-d", text: "75" },
  ], correctOptionId: "q8-d" },
];
