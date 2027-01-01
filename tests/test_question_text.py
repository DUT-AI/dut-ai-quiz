import pytest

from core.question_text import strip_question_number


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("1. Điều gì phân biệt Stacking?", "Điều gì phân biệt Stacking?"),
        ("Câu 2: 2024 là năm nhuận?", "2024 là năm nhuận?"),
        ("Câu hỏi số 3 – 2 + 3 bằng bao nhiêu?", "2 + 3 bằng bao nhiêu?"),
        ("Question 4) What is 3.14?", "What is 3.14?"),
        ("5)\nTrong 6-fold, mỗi lần fit dùng gì?", "Trong 6-fold, mỗi lần fit dùng gì?"),
        ("(6) Chọn đáp án đúng.", "Chọn đáp án đúng."),
        ("[7] Chọn đáp án đúng.", "Chọn đáp án đúng."),
        ("2024 là năm nhuận?", "2024 là năm nhuận?"),
        ("3.14 là số gì?", "3.14 là số gì?"),
        ("2 + 3 bằng bao nhiêu?", "2 + 3 bằng bao nhiêu?"),
        ("Câu nào có số 2?", "Câu nào có số 2?"),
        ("1. ", ""),
    ],
)
def test_strip_question_number(source: str, expected: str) -> None:
    assert strip_question_number(source) == expected
