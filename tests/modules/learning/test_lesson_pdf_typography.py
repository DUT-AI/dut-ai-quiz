import base64
import io
from unittest.mock import Mock

import pymupdf
import pytest
from PIL import Image

from modules.learning.infrastructure.pdf.lesson_pdf_renderer import LessonPdfRenderer


def text_spans(page):
    return [
        span
        for block in page.get_text("dict")["blocks"]
        if "lines" in block
        for line in block["lines"]
        for span in line["spans"]
    ]


@pytest.mark.asyncio
async def test_inline_code_shares_baseline_and_has_visible_highlight():
    pdf = await LessonPdfRenderer(Mock()).render(
        "Code typography",
        """# Alignment

Paragraph before `paragraph_code` after.

- List before `list_code` after.

| Header before `header_code` after. | Other |
| --- | --- |
| Row before `row_code` after. | Text |

```python
block_code = 1
```
""",
    )
    with pymupdf.open(stream=pdf, filetype="pdf") as document:
        page = document[2]
        spans = text_spans(page)
        for marker, prefix in [
            ("paragraph_code", "Paragraph before "),
            ("list_code", "List before "),
            ("header_code", "Header before "),
            ("row_code", "Row before "),
        ]:
            code = next(span for span in spans if span["text"] == marker)
            normal = next(span for span in spans if prefix in span["text"])
            assert code["origin"][1] == pytest.approx(normal["origin"][1], abs=0.05)
            assert code["font"] == "IBMPlexMono-Bold"
            # A visible background, rather than the previous almost-white tint.
            backgrounds = [
                drawing
                for drawing in page.get_drawings()
                if drawing["fill"] is not None
                and drawing["rect"].intersects(pymupdf.Rect(code["bbox"]))
                and drawing["rect"].width < 200
            ]
            assert any(max(drawing["fill"]) < 0.93 for drawing in backgrounds)
        block = next(span for span in spans if "block_code = 1" in span["text"])
        assert block["font"] == "IBMPlexMono"


@pytest.mark.asyncio
async def test_code_background_does_not_leave_empty_strip_after_page_break():
    buffer = io.BytesIO()
    Image.new("RGB", (400, 600), "#c8dfd1").save(buffer, format="PNG")
    image = base64.b64encode(buffer.getvalue()).decode("ascii")
    code = "".join(f"value_{index} = {index}\n" for index in range(12))
    source = (
        "# Pagination\n\n"
        + "| Heading | Description |\n| --- | --- |\n| A | Text |\n\n" * 2
        + f"```python\n{code}```\n\n" * 2
        + f"![image.png](data:image/png;base64,{image})\n\n"
        + "## Notes\n\nAfter the image.\n\n"
        + "Normal paragraph with text.\n\n" * 10
    )
    pdf = await LessonPdfRenderer(Mock()).render("Pagination", source)
    with pymupdf.open(stream=pdf, filetype="pdf") as document:
        assert len(document) >= 4
        assert "After the image." in "\n".join(page.get_text() for page in document)
        for page in list(document)[2:]:
            spans = text_spans(page)
            # The regression replays shaded pre/table-header padding on later
            # pages, creating horizontal bars that contain no text.
            orphan_backgrounds = [
                drawing
                for drawing in page.get_drawings()
                if drawing["fill"] is not None
                and min(drawing["fill"]) > 0.94
                and drawing["rect"].width > 5
                and drawing["rect"].height > 0
                and not any(
                    drawing["rect"].intersects(pymupdf.Rect(span["bbox"]))
                    for span in spans
                )
            ]
            assert not orphan_backgrounds


@pytest.mark.asyncio
async def test_long_code_block_can_still_split_without_losing_lines():
    lines = [f"line_{index:03} = {index}" for index in range(130)]
    source = "# Long code\n\n```python\n" + "\n".join(lines) + "\n```\n"
    pdf = await LessonPdfRenderer(Mock()).render("Long code", source)
    with pymupdf.open(stream=pdf, filetype="pdf") as document:
        body = list(document)[2:]
        assert len(body) >= 3
        text = "\n".join(page.get_text() for page in body)
        assert all(line in text for line in lines)
