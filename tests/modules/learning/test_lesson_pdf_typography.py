import base64
import io
from unittest.mock import Mock

import pymupdf
import pytest
from PIL import Image

from modules.learning.application.ports import LessonPdfAssetError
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
async def test_modern_technical_elements_code_callouts_tables_and_toc():
    pdf = await LessonPdfRenderer(Mock()).render(
        "Bagging & Ensemble Methods",
        """# Alignment

Paragraph before `paragraph_code` after.

- List before `list_code` after.

> [!TIP] Mẹo huấn luyện
> Sử dụng `n_estimators=100` để giảm phương sai.

Bảng 1: So sánh mô hình.

| Header before `header_code` after. | Other |
| --- | --- |
| Row before `row_code` after. | Text |

```python
block_code = 1
```
""",
    )
    with pymupdf.open(stream=pdf, filetype="pdf") as document:
        assert len(document) >= 3
        cover_text = document[0].get_text()
        assert "CLB DUT AI" in cover_text
        assert "Bagging & Ensemble Methods" in cover_text

        toc_text = document[1].get_text()
        assert "Mục lục" in toc_text
        assert "Alignment" in toc_text
        assert len(document[1].get_links()) >= 1

        page = document[2]
        body_text = page.get_text()
        assert "PYTHON" in body_text
        assert "Mẹo huấn luyện" in body_text
        assert "[!TIP]" not in body_text
        assert "block_code = 1" in body_text

        spans = text_spans(page)
        for marker in ("paragraph_code", "list_code", "header_code", "row_code"):
            code_span = next(span for span in spans if marker in span["text"])
            assert "IBMPlexMono" in code_span["font"]


@pytest.mark.asyncio
async def test_code_and_image_pagination_renders_all_sections():
    buffer = io.BytesIO()
    Image.new("RGB", (400, 600), "#c8dfd1").save(buffer, format="PNG")
    image = base64.b64encode(buffer.getvalue()).decode("ascii")
    code = "".join(f"value_{index} = {index}\n" for index in range(12))
    source = (
        "# Pagination\n\n"
        + "| Heading | Description |\n| --- | --- |\n| A | Text |\n\n" * 2
        + f"```python\n{code}```\n\n" * 2
        + f"![Biểu đồ minh họa](data:image/png;base64,{image})\n\n"
        + "## Notes\n\nAfter the image.\n\n"
        + "Normal paragraph with text.\n\n" * 10
    )
    pdf = await LessonPdfRenderer(Mock()).render("Pagination", source)
    with pymupdf.open(stream=pdf, filetype="pdf") as document:
        assert len(document) >= 4
        full_text = "\n".join(page.get_text() for page in document)
        assert "After the image." in full_text
        assert "Biểu đồ minh họa" in full_text
        assert sum(len(page.get_images()) for page in list(document)[2:]) >= 1


@pytest.mark.asyncio
async def test_long_code_block_splits_across_pages_without_losing_lines():
    lines = [f"line_{index:03} = {index}" for index in range(130)]
    source = "# Long code\n\n```python\n" + "\n".join(lines) + "\n```\n"
    pdf = await LessonPdfRenderer(Mock()).render("Long code", source)
    with pymupdf.open(stream=pdf, filetype="pdf") as document:
        body = list(document)[2:]
        assert len(body) >= 2
        text = "\n".join(page.get_text() for page in body)
        assert all(line in text for line in lines)


@pytest.mark.asyncio
async def test_invalid_image_raises_lesson_pdf_asset_error():
    with pytest.raises(LessonPdfAssetError, match="ảnh 1"):
        await LessonPdfRenderer(Mock()).render(
            "Broken image",
            "# Broken\n\n![broken](data:image/png;base64,not-valid-base64!!!)\n",
        )


@pytest.mark.asyncio
async def test_h1_starts_on_new_page():
    pdf = await LessonPdfRenderer(Mock()).render(
        "Chapters",
        "# Chương 1\n\nNội dung chương 1.\n\n# Chương 2\n\nNội dung chương 2.\n",
    )
    with pymupdf.open(stream=pdf, filetype="pdf") as document:
        # Page 0: Cover, Page 1: TOC, Page 2: Chương 1, Page 3: Chương 2
        assert len(document) == 4
        assert "Chương 1" in document[2].get_text()
        assert "Chương 2" in document[3].get_text()


@pytest.mark.asyncio
async def test_mermaid_renders_via_kroki_and_falls_back_when_disabled(monkeypatch):
    buffer = io.BytesIO()
    Image.new("RGB", (600, 320), "#eef4f0").save(buffer, format="PNG")
    png_bytes = buffer.getvalue()

    source = "# Diagram\n\n```mermaid\nsequenceDiagram\n  A->>B: Hello\n```\n"

    # 1. When Kroki URL is empty, fallback to code block gracefully.
    monkeypatch.setattr("core.config.pdf_settings.kroki_api_url", "")
    pdf_fallback = await LessonPdfRenderer(Mock()).render("Diagram", source)
    with pymupdf.open(stream=pdf_fallback, filetype="pdf") as doc:
        body_text = doc[2].get_text()
        assert "MERMAID" in body_text
        assert "sequenceDiagram" in body_text

    # 2. When Kroki URL is configured, embed rendered PNG diagram.
    import httpx

    monkeypatch.setattr("core.config.pdf_settings.kroki_api_url", "http://kroki:8000")

    async def fake_post(self, url, *, content=None, headers=None, **kwargs):
        assert url == "http://kroki:8000/mermaid/png"
        assert b"sequenceDiagram" in (content or b"")
        return httpx.Response(
            200, content=png_bytes, request=httpx.Request("POST", url)
        )

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)
    pdf_rendered = await LessonPdfRenderer(Mock()).render("Diagram", source)
    with pymupdf.open(stream=pdf_rendered, filetype="pdf") as doc:
        assert len(doc[2].get_images()) >= 1
        assert "sequenceDiagram" not in doc[2].get_text()


@pytest.mark.asyncio
async def test_auto_heading_numbering_and_circular_bullets():
    source = """# Giới thiệu

## 1.1 Khái niệm

## Kiến trúc

### Thành phần lõi

- Mục 1
- Mục 2
"""
    pdf = await LessonPdfRenderer(Mock()).render("Numbering", source)
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        toc_text = doc[1].get_text()
        body_text = doc[2].get_text()
        assert "1." in toc_text and "1.1" in toc_text and "1.2.1" in toc_text
        assert "1. Giới thiệu" in body_text
        assert "1.1 Khái niệm" in body_text
        assert "1.1 1.1" not in body_text
        assert "1.2 Kiến trúc" in body_text
        assert "1.2.1 Thành phần lõi" in body_text
        assert "•" in body_text


@pytest.mark.asyncio
async def test_heading_strips_bold_for_uniform_toc_and_preserves_small_image_size():
    small_buf = io.BytesIO()
    Image.new("RGB", (200, 150), "#c8dfd1").save(small_buf, format="PNG")
    small_b64 = base64.b64encode(small_buf.getvalue()).decode("ascii")

    large_buf = io.BytesIO()
    Image.new("RGB", (1200, 600), "#244d32").save(large_buf, format="PNG")
    large_b64 = base64.b64encode(large_buf.getvalue()).decode("ascii")

    source = f"""# Softmax

## Tổng quan

### Ý tưởng

### **Đặc điểm**

![Ảnh nhỏ](data:image/png;base64,{small_b64})

![Ảnh lớn](data:image/png;base64,{large_b64})
"""
    pdf = await LessonPdfRenderer(Mock()).render("Softmax", source)
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        toc_spans = text_spans(doc[1])
        h1_toc_span = next(s for s in toc_spans if "Softmax" in s["text"])
        normal_span = next(s for s in toc_spans if "Ý tưởng" in s["text"])
        bold_md_span = next(s for s in toc_spans if "Đặc điểm" in s["text"])
        assert normal_span["font"] == bold_md_span["font"]
        assert "Bold" not in h1_toc_span["font"]
        assert "Bold" not in normal_span["font"]

        body_spans = text_spans(doc[2])
        h1_body = next(
            s for s in body_spans if "Softmax" in s["text"] and s["size"] > 15
        )
        h3_body = next(s for s in body_spans if "Ý tưởng" in s["text"])
        assert "SmBld" in h1_body["font"]
        assert "Medm" in h3_body["font"]

        # Verify small image is rendered significantly narrower than large image.
        image_rects = [
            doc[2].get_image_bbox(info) for info in doc[2].get_images(full=True)
        ]
        widths = sorted(rect.width for rect in image_rects)
        assert len(widths) == 2
        assert widths[0] < widths[1] * 0.5


@pytest.mark.asyncio
async def test_aside_and_gfm_callouts_render_cleanly():
    source = """# Callouts

<aside>
**Ghi chú quan trọng:** Nội dung bên trong thẻ aside với `inline_code`.
</aside>

> [!NOTE]
> Đây là ghi chú chuẩn GFM.

> [!WARNING] Cảnh báo tràn số
> Nên trừ giá trị cực đại trước khi tính hàm mũ.
"""
    pdf = await LessonPdfRenderer(Mock()).render("Callouts", source)
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        body = doc[2].get_text()
        assert "Ghi chú quan trọng:" in body
        assert "inline_code" in body
        assert "LƯU Ý" in body
        assert "Đây là ghi chú chuẩn GFM." in body
        assert "Cảnh báo tràn số" in body
        assert "Nên trừ giá trị cực đại" in body
        assert "[!NOTE]" not in body
        assert "[!WARNING]" not in body
        assert "<aside>" not in body

        spans = text_spans(doc[2])
        strong_span = next(s for s in spans if "Ghi chú quan trọng:" in s["text"])
        assert "SemiBold" in strong_span["font"]
