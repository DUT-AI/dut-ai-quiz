import re

# Bare numbers need a list delimiter and a gap. In particular, "3.14",
# "2024 là năm nhuận?" and "2 + 3" are part of the question.
_QUESTION_PREFIX = re.compile(
    r"^\s*(?:"
    r"(?:câu(?:\s+hỏi)?|question|q)\s*(?:số\s*)?\d+"
    r"(?:\s*[.):：–—-]\s*|\s+|$)"
    r"|(?:\d{1,3}[.):：]|\(\d{1,3}\)|\[\d{1,3}\])(?:\s+|$)"
    r")",
    re.IGNORECASE,
)


def strip_question_number(text: str) -> str:
    return _QUESTION_PREFIX.sub("", text, count=1).strip()
