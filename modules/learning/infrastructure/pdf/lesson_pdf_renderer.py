from __future__ import annotations

import asyncio
import base64
import binascii
import html
import io
import math
import re
import tempfile
from pathlib import Path
from typing import Any, cast
from urllib.parse import unquote, urljoin, urlsplit

import httpx
import pymupdf
from markdown_it import MarkdownIt
from markdown_it.renderer import RendererHTML
from mdit_py_plugins.dollarmath import dollarmath_plugin

from core.config import s3_settings
from core.storage import IS3Client
from core.storage.keys import image_content_type, storage_key
from modules.learning.application.ports import LessonPdfAssetError
from modules.learning.infrastructure.pdf.math_renderer import LessonMathRenderer


class LessonPdfRenderer:
    """Render lesson Markdown with branded pages and embedded IBM Plex fonts."""

    _PAGE = pymupdf.Rect(0, 0, 595, 842)
    _CONTENT = pymupdf.Rect(54, 58, 541, 780)
    _FONT_DIR = Path(__file__).parent / "fonts" / "ibm-plex"
    _MAX_IMAGES = 40
    _MAX_IMAGE_BYTES = 12 * 1024 * 1024

    def __init__(self, storage: IS3Client) -> None:
        self._storage = storage

    async def render(self, title: str, content_md: str) -> bytes:
        markdown = (
            MarkdownIt("commonmark")
            .enable("table")
            .use(dollarmath_plugin, double_inline=True, allow_labels=False)
        )
        source = self._convert_html_images(content_md or "")
        tokens = markdown.parse(source)
        headings: list[tuple[str, str, int]] = []
        image_sources: list[str] = []

        for index, token in enumerate(tokens):
            if token.type == "heading_open":
                inline = tokens[index + 1]
                heading_id = f"lesson-heading-{len(headings) + 1}"
                token.attrSet("id", heading_id)
                label = "".join(
                    child.content
                    for child in (inline.children or [])
                    if child.type in {"text", "code_inline", "image", "math_inline"}
                ).strip()
                headings.append((heading_id, label, int(token.tag[1:])))
            elif token.type == "table_open":
                self._mark_table_caption(tokens, index)
            elif token.type == "inline":
                for child in token.children or []:
                    if child.type == "image":
                        source_url = str(child.attrGet("src") or "")
                        if source_url not in image_sources:
                            image_sources.append(source_url)

        if len(image_sources) > self._MAX_IMAGES:
            raise LessonPdfAssetError(
                f"Lesson có quá nhiều ảnh để xuất PDF (tối đa {self._MAX_IMAGES})."
            )
        missing_fonts = [
            name for name in self._font_names() if not (self._FONT_DIR / name).is_file()
        ]
        if missing_fonts:
            raise RuntimeError(
                f"IBM Plex font files are missing: {', '.join(missing_fonts)}"
            )

        with tempfile.TemporaryDirectory(prefix="lesson-pdf-") as temp_name:
            temp_dir = Path(temp_name)
            archive_dir = temp_dir / "archive"
            image_archive_dir = archive_dir / "images"
            image_archive_dir.mkdir(parents=True)

            image_paths = await self._fetch_images(image_sources, image_archive_dir)
            return await asyncio.to_thread(
                self._build_pdf_bytes,
                title,
                markdown,
                tokens,
                headings,
                image_paths,
                archive_dir,
            )

    def _build_pdf_bytes(
        self,
        title: str,
        markdown: MarkdownIt,
        tokens: list[Any],
        headings: list[tuple[str, str, int]],
        image_paths: dict[str, str],
        archive_dir: Path,
    ) -> bytes:
        font_archive_dir = archive_dir / "fonts"
        font_archive_dir.mkdir(parents=True, exist_ok=True)
        for name in self._font_names():
            (font_archive_dir / name).write_bytes((self._FONT_DIR / name).read_bytes())

        for token in tokens:
            if token.type != "inline":
                continue
            for child in token.children or []:
                if child.type == "image":
                    source_url = str(child.attrGet("src") or "")
                    child.attrSet("src", image_paths[source_url])

        html_renderer = cast(RendererHTML, markdown.renderer)
        html_renderer.rules["image"] = self._render_image
        math_renderer = LessonMathRenderer(
            archive_dir,
            max_width=self._CONTENT.width - 22,
            max_height=self._CONTENT.height - 24,
        )
        for rule in ("math_inline", "math_inline_double", "math_block"):
            html_renderer.rules[rule] = math_renderer.render
        styles = self._styles()
        archive = pymupdf.Archive(str(archive_dir))
        sections = self._split_at_h1(tokens)
        content_document = pymupdf.open()
        document = pymupdf.open()
        heading_pages: dict[str, tuple[int, float]] = {}
        # PyMuPDF accepts fractional point sizes; its generated hints use int defaults.
        story_writer: Any = pymupdf.Story.write_stabilized_with_links

        try:
            for section in sections:
                rendered_section = markdown.renderer.render(
                    section, markdown.options, {}
                )
                if not rendered_section.strip():
                    continue
                positions = []
                section_document = story_writer(
                    lambda _positions, content=rendered_section: content,
                    self._rect_fn,
                    user_css=styles,
                    em=10.5,
                    positionfn=positions.append,
                    archive=archive,
                )
                try:
                    page_offset = content_document.page_count
                    for position in positions:
                        heading_id = getattr(position, "id", None)
                        if heading_id and heading_id.startswith("lesson-heading-"):
                            heading_pages[heading_id] = (
                                page_offset + position.page_num,
                                position.rect[1],
                            )
                    content_document.insert_pdf(section_document)
                finally:
                    section_document.close()

            if content_document.page_count == 0:
                content_document.new_page(width=595, height=842)

            self._draw_cover(document, title)
            document.new_page(width=595, height=842)
            link_targets = self._draw_contents(document[1], headings, heading_pages)
            document.insert_pdf(content_document)
            toc_page = document[1]
            for link_rect, body_page, target_y in link_targets:
                toc_page.insert_link(
                    {
                        "kind": pymupdf.LINK_GOTO,
                        "from": link_rect,
                        "page": body_page + 1,
                        "to": pymupdf.Point(self._CONTENT.x0, target_y),
                    }
                )

            document.set_metadata({"title": title, "author": "CLB DUT AI"})
            self._add_running_header_and_page_number(document)
            return document.tobytes(garbage=4, deflate=True)
        finally:
            content_document.close()
            document.close()

    @staticmethod
    def _font_names() -> tuple[str, ...]:
        return (
            "IBMPlexSerif-Regular.ttf",
            "IBMPlexSerif-Bold.ttf",
            "IBMPlexSerif-Italic.ttf",
            "IBMPlexSerif-BoldItalic.ttf",
            "IBMPlexSans-Regular.ttf",
            "IBMPlexSans-Medium.ttf",
            "IBMPlexSans-SemiBold.ttf",
            "IBMPlexSans-Bold.ttf",
            "IBMPlexSans-Italic.ttf",
            "IBMPlexMono-Regular.ttf",
            "IBMPlexMono-Bold.ttf",
        )

    @staticmethod
    def _styles() -> str:
        return """
            @font-face { font-family: 'IBM Plex Serif'; src: url('fonts/IBMPlexSerif-Regular.ttf'); font-weight: 400; }
            @font-face { font-family: 'IBM Plex Serif Bold'; src: url('fonts/IBMPlexSerif-Bold.ttf'); }
            @font-face { font-family: 'IBM Plex Serif Italic'; src: url('fonts/IBMPlexSerif-Italic.ttf'); }
            @font-face { font-family: 'IBM Plex Serif Bold Italic'; src: url('fonts/IBMPlexSerif-BoldItalic.ttf'); }
            @font-face { font-family: 'IBM Plex Sans'; src: url('fonts/IBMPlexSans-Regular.ttf'); font-weight: 400; }
            @font-face { font-family: 'IBM Plex Sans Medium'; src: url('fonts/IBMPlexSans-Medium.ttf'); }
            @font-face { font-family: 'IBM Plex Sans SemiBold'; src: url('fonts/IBMPlexSans-SemiBold.ttf'); }
            @font-face { font-family: 'IBM Plex Sans Bold'; src: url('fonts/IBMPlexSans-Bold.ttf'); }
            @font-face { font-family: 'IBM Plex Sans Italic'; src: url('fonts/IBMPlexSans-Italic.ttf'); }
            @font-face { font-family: 'IBM Plex Mono'; src: url('fonts/IBMPlexMono-Regular.ttf'); font-weight: 400; }
            @font-face { font-family: 'IBM Plex Mono Bold'; src: url('fonts/IBMPlexMono-Bold.ttf'); }

            body { font-family: 'IBM Plex Serif'; font-size: 10.5pt; line-height: 1.45; color: #202020; text-align: left; }
            p, li, td { font-family: 'IBM Plex Serif'; font-size: 10.5pt; line-height: 1.45; }
            p { margin: 0 0 8pt; }
            ul, ol { margin: 0 0 8pt; padding-left: 22pt; }
            li { margin-bottom: 3pt; }
            h1, h2, h3, h4 { color: #244d32; }
            h1 { font-family: 'IBM Plex Sans Bold'; font-size: 20pt; line-height: 1.2; margin: 0 0 12pt; background: transparent; }
            h2 { font-family: 'IBM Plex Sans SemiBold'; font-size: 14pt; line-height: 1.3; margin: 18pt 0 6pt; }
            h3 { font-family: 'IBM Plex Sans Medium'; font-size: 11.5pt; line-height: 1.3; margin: 12pt 0 4pt; }
            h4 { font-family: 'IBM Plex Sans Medium'; font-size: 10.5pt; line-height: 1.3; margin: 10pt 0 4pt; }
            strong, b { font-family: 'IBM Plex Serif Bold'; }
            em, i { font-family: 'IBM Plex Serif Italic'; }
            strong em, em strong, b i, i b { font-family: 'IBM Plex Serif Bold Italic'; }
            a { color: #244d32; }
            /* Avoid vertical padding on shaded boxes: MuPDF replays it after page breaks. */
            pre { white-space: pre-wrap; background: #F6F8FA; padding: 0 8pt; margin: 8pt 0; font-family: 'IBM Plex Mono'; font-size: 9pt; line-height: 1.35; font-variant-ligatures: none; }
            pre code { font-family: 'IBM Plex Mono'; font-size: 9pt; line-height: 1.35; font-variant-ligatures: none; color: #202020; background: transparent; }
            code { font-family: 'IBM Plex Mono Bold'; font-size: 9.5pt; font-variant-ligatures: none; color: #142a20; background: #dfe8e2; }
            blockquote { margin: 10pt 0; padding: 4pt 10pt; border-left: 2pt solid #b6c8bc; color: #444; }
            figure.image-figure { text-align: center; margin: 12pt 0 8pt; }
            figure.image-figure img { max-width: 100%; max-height: 390pt; height: auto; }
            figure.image-figure figcaption, p.table-caption, p.table-caption *, table caption { font-family: 'IBM Plex Sans Italic'; font-size: 9pt; font-weight: 400; line-height: 1.3; color: #555555; text-align: center; }
            figure.image-figure figcaption { margin-top: 4pt; }
            .math-block { text-align: center; margin: 12pt 0; break-inside: avoid; }
            img.math-formula { max-width: 100%; }
            p.table-caption { margin: 0 0 5pt; }
            table { border-collapse: collapse; width: 100%; margin: 6pt 0 10pt; }
            /* Baseline cell alignment also keeps mixed inline fonts aligned in MuPDF. */
            th, td { border: 0.5pt solid #777; padding: 4pt 5pt; vertical-align: baseline; }
            th { font-family: 'IBM Plex Sans SemiBold'; font-size: 9.5pt; line-height: 2.25; padding: 0 5pt; background: #F6F8FA; }
            tr { break-inside: avoid; }
        """

    @staticmethod
    def _rect_fn(_rect_num, _filled):
        return LessonPdfRenderer._PAGE, LessonPdfRenderer._CONTENT, pymupdf.Identity

    @staticmethod
    def _split_at_h1(tokens: list[Any]) -> list[list[Any]]:
        sections: list[list[Any]] = []
        current: list[Any] = []
        for token in tokens:
            if token.type == "heading_open" and token.tag == "h1" and current:
                sections.append(current)
                current = []
            current.append(token)
        if current:
            sections.append(current)
        return sections

    def _render_image(self, tokens, index, _options, _env) -> str:
        token = tokens[index]
        src = html.escape(token.attrGet("src") or "", quote=True)
        alt_text = (token.content or token.attrGet("alt") or "").strip()
        alt = html.escape(alt_text, quote=True)
        is_filename = re.fullmatch(
            r"[^/\\\r\n]+\.(?:png|jpe?g|gif|webp|svg|avif|bmp|tiff?|ico)",
            alt_text,
            re.IGNORECASE,
        )
        caption = (
            f"<figcaption>{alt}</figcaption>" if alt_text and not is_filename else ""
        )
        return (
            '<figure class="image-figure">'
            f'<img src="{src}" alt="{alt}" />{caption}'
            "</figure>"
        )

    @staticmethod
    def _convert_html_images(content: str) -> str:
        image_tag = re.compile(r"<img\b[^>]*>", re.IGNORECASE | re.DOTALL)
        attribute = re.compile(r"([\w:-]+)\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))")

        def replace(match: re.Match) -> str:
            attrs = {
                item.group(1).lower(): next(
                    value for value in item.groups()[1:] if value is not None
                )
                for item in attribute.finditer(match.group(0))
            }
            src = attrs.get("src")
            if not src:
                return ""
            src = html.unescape(src)
            alt = html.unescape(attrs.get("alt", "")).replace("]", r"\]")
            return f"\n\n![{alt}](<{src}>)\n\n"

        return image_tag.sub(replace, content)

    @staticmethod
    def _mark_table_caption(tokens: list[Any], table_index: int) -> None:
        if table_index < 3:
            return
        paragraph_open, inline, paragraph_close = tokens[table_index - 3 : table_index]
        if (
            paragraph_open.type != "paragraph_open"
            or inline.type != "inline"
            or paragraph_close.type != "paragraph_close"
        ):
            return
        text = re.sub(r"^[*_~]+|[*_~]+$", "", inline.content.strip()).strip()
        if re.match(r"^(?:Bảng|Table)\s*(?:\d+|[:.])", text, re.IGNORECASE):
            paragraph_open.attrSet("class", "table-caption")
            inline.children = [
                child
                for child in (inline.children or [])
                if child.type not in {"strong_open", "strong_close"}
            ]

    def _allowed_image_origins(self) -> set[tuple[str, str]]:
        origins = {
            ("https", "s3.dutai.io.vn"),
            ("https", "minio.dutai.site"),
            ("https", "lms.dutai.io.vn"),
        }
        for endpoint in (
            s3_settings.s3_public_endpoint_url,
            s3_settings.s3_endpoint_url,
        ):
            if not endpoint:
                continue
            parsed = urlsplit(endpoint)
            if parsed.scheme and parsed.netloc:
                origins.add((parsed.scheme.lower(), parsed.netloc.lower()))
        return origins

    async def _fetch_images(
        self, sources: list[str], image_dir: Path
    ) -> dict[str, str]:
        if not sources:
            return {}
        allowed_origins = self._allowed_image_origins()
        timeout = httpx.Timeout(12.0, connect=5.0)
        semaphore = asyncio.Semaphore(4)
        total_bytes = 0
        total_bytes_lock = asyncio.Lock()
        async with httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=False,
            headers={"User-Agent": "DUT-AI-Lesson-PDF/1.0"},
        ) as client:

            async def fetch_to_archive(index: int, source: str) -> str:
                nonlocal total_bytes
                async with semaphore:
                    data, media_type = await self._fetch_one_image(
                        client, source, allowed_origins
                    )
                    async with total_bytes_lock:
                        if total_bytes + len(data) > 48 * 1024 * 1024:
                            raise LessonPdfAssetError(
                                "Tổng dung lượng ảnh trong lesson vượt quá 48 MB."
                            )
                        total_bytes += len(data)
                    filename = (
                        f"image-{index + 1}{self._image_suffix(media_type, source)}"
                    )
                    (image_dir / filename).write_bytes(data)
                    return f"images/{filename}"

            results = await asyncio.gather(
                *(
                    fetch_to_archive(index, source)
                    for index, source in enumerate(sources)
                ),
                return_exceptions=True,
            )
        output: dict[str, str] = {}
        for index, (source, result) in enumerate(zip(sources, results, strict=True)):
            if isinstance(result, BaseException):
                raise LessonPdfAssetError(
                    f"Không thể tải ảnh trong nội dung lesson (ảnh {index + 1})."
                ) from result
            output[source] = result
        return output

    async def _fetch_one_image(
        self,
        client: httpx.AsyncClient,
        source: str,
        allowed_origins: set[tuple[str, str]],
    ) -> tuple[bytes, str]:
        if not source.strip():
            raise LessonPdfAssetError("Ảnh trong lesson chưa có URL nguồn.")
        if source.startswith("data:image/"):
            header, encoded = source.split(",", 1)
            if ";base64" not in header:
                raise LessonPdfAssetError("Ảnh nhúng phải dùng định dạng base64.")
            try:
                data = base64.b64decode(encoded, validate=True)
            except (binascii.Error, ValueError) as exc:
                raise LessonPdfAssetError("Dữ liệu ảnh nhúng không hợp lệ.") from exc
            if len(data) > self._MAX_IMAGE_BYTES:
                raise LessonPdfAssetError("Một ảnh vượt quá giới hạn 12 MB.")
            return self._normalize_image(data, header[5:].split(";", 1)[0])

        url = urljoin("https://lms.dutai.io.vn/", source)
        parsed = urlsplit(url)
        origin = (parsed.scheme.lower(), parsed.netloc.lower())
        if origin not in allowed_origins or parsed.scheme.lower() not in {
            "http",
            "https",
        }:
            raise LessonPdfAssetError(
                "URL ảnh không thuộc nguồn lưu trữ được cho phép."
            )

        # Read directly from configured S3 storage when URL targets our own bucket.
        configured_origins = {
            (urlsplit(ep).scheme.lower(), urlsplit(ep).netloc.lower())
            for ep in (s3_settings.s3_public_endpoint_url, s3_settings.s3_endpoint_url)
            if ep
        }
        bucket_prefix = f"/{s3_settings.s3_bucket_name}/"
        if (
            s3_settings.s3_bucket_name
            and origin in configured_origins
            and parsed.path.startswith(bucket_prefix)
        ):
            raw_key = unquote(parsed.path[len(bucket_prefix) :])
            key = storage_key(raw_key, tiered=s3_settings.s3_tiered_keys)
            data = await asyncio.to_thread(
                self._storage.read_object,
                s3_settings.s3_bucket_name,
                key,
                max_bytes=self._MAX_IMAGE_BYTES,
            )
            return self._normalize_image(data, image_content_type(key) or "image/png")

        async with client.stream("GET", url) as response:
            response.raise_for_status()
            content_length = response.headers.get("content-length")
            if content_length:
                try:
                    if int(content_length) > self._MAX_IMAGE_BYTES:
                        raise LessonPdfAssetError("Một ảnh vượt quá giới hạn 12 MB.")
                except ValueError:
                    pass
            chunks = []
            total = 0
            async for chunk in response.aiter_bytes():
                total += len(chunk)
                if total > self._MAX_IMAGE_BYTES:
                    raise LessonPdfAssetError("Một ảnh vượt quá giới hạn 12 MB.")
                chunks.append(chunk)
            data = b"".join(chunks)
            media_type = response.headers.get("content-type", "").split(";", 1)[0]
            return self._normalize_image(data, media_type)

    @staticmethod
    def _normalize_image(data: bytes, media_type: str) -> tuple[bytes, str]:
        if media_type == "image/svg+xml" or data.lstrip().startswith(b"<svg"):
            return data, "image/svg+xml"
        try:
            from PIL import Image

            with Image.open(io.BytesIO(data)) as image:
                image.load()
                if image.format == "JPEG" and image.mode in {"RGB", "L"}:
                    return data, "image/jpeg"
                output = io.BytesIO()
                image.convert("RGBA" if "A" in image.getbands() else "RGB").save(
                    output, format="PNG"
                )
                return output.getvalue(), "image/png"
        except Exception as exc:
            raise LessonPdfAssetError(
                "Định dạng ảnh lesson không được hỗ trợ."
            ) from exc

    @staticmethod
    def _image_suffix(media_type: str, source: str = "") -> str:
        if media_type == "image/svg+xml":
            return ".svg"
        if media_type == "image/jpeg":
            return ".jpg"
        if media_type == "image/png":
            return ".png"
        suffix = Path(urlsplit(source).path).suffix.lower()
        return suffix if suffix in {".png", ".jpg", ".jpeg", ".svg"} else ".png"

    @staticmethod
    def _draw_cover(document, title: str) -> None:
        page = document.new_page(width=595, height=842)
        page.insert_textbox(
            pymupdf.Rect(60, 270, 535, 310),
            "CLB DUT AI",
            fontsize=18,
            color=(0.15, 0.30, 0.20),
            align=pymupdf.TEXT_ALIGN_CENTER,
            fontfile=str(LessonPdfRenderer._FONT_DIR / "IBMPlexSans-SemiBold.ttf"),
            fontname="plex-sans-semibold-cover",
        )
        page.insert_textbox(
            pymupdf.Rect(65, 355, 530, 520),
            title,
            fontsize=27,
            color=(0.12, 0.16, 0.13),
            align=pymupdf.TEXT_ALIGN_CENTER,
            fontfile=str(LessonPdfRenderer._FONT_DIR / "IBMPlexSans-Bold.ttf"),
            fontname="plex-sans-bold-cover",
        )
        page.insert_textbox(
            pymupdf.Rect(80, 535, 515, 570),
            "(Tài liệu nội bộ)",
            fontsize=15,
            color=(0.35, 0.35, 0.35),
            align=pymupdf.TEXT_ALIGN_CENTER,
            fontfile=str(LessonPdfRenderer._FONT_DIR / "IBMPlexSerif-Regular.ttf"),
            fontname="plex-serif-regular-cover",
        )

    @staticmethod
    def _draw_contents(page, headings, heading_pages):
        sans_bold = str(LessonPdfRenderer._FONT_DIR / "IBMPlexSans-Bold.ttf")
        sans_regular = str(LessonPdfRenderer._FONT_DIR / "IBMPlexSans-Regular.ttf")
        page.insert_textbox(
            pymupdf.Rect(60, 75, 535, 115),
            "Mục lục",
            fontsize=22,
            color=(0.15, 0.30, 0.20),
            align=pymupdf.TEXT_ALIGN_CENTER,
            fontfile=sans_bold,
            fontname="plex-sans-bold-toc-title",
        )
        top_level = min((item[2] for item in headings), default=1)
        toc_headings = [item for item in headings if item[2] == top_level]
        if not toc_headings:
            page.insert_text(
                (70, 150),
                "Chưa có tiêu đề nội dung.",
                fontsize=10,
                fontfile=sans_regular,
                fontname="plex-sans-regular-toc-empty",
            )
            return []

        columns = max(1, math.ceil(len(toc_headings) / 42))
        rows_per_column = math.ceil(len(toc_headings) / columns)
        line_height = min(14.0, 630 / rows_per_column)
        font_size = 9.5 if columns == 1 else max(8.0, 10.0 - 0.45 * (columns - 1))
        content_left, content_right = 58.0, 537.0
        column_gap = 8.0
        column_width = (
            content_right - content_left - column_gap * (columns - 1)
        ) / columns
        font_metrics: Any = pymupdf.Font(fontfile=sans_regular)
        links = []

        for index, (heading_id, label, _level) in enumerate(toc_headings):
            column = index // rows_per_column
            row = index % rows_per_column
            left = content_left + column * (column_width + column_gap)
            baseline = 145 + row * line_height
            row_rect = pymupdf.Rect(
                left, baseline - 9, left + column_width, baseline + 3
            )
            target = heading_pages.get(heading_id)
            page_number = target[0] + 2 if target else ""
            page_space = 23.0
            title_width = max(20.0, row_rect.width - page_space - 3)
            text = label
            while (
                text
                and font_metrics.text_length(text, fontsize=font_size) > title_width
            ):
                text = text[:-2] + "…" if len(text) > 1 else ""
            page.insert_text(
                (row_rect.x0, baseline),
                text,
                fontsize=font_size,
                fontfile=sans_regular,
                fontname=f"plex-sans-toc-{column}",
            )
            page.insert_text(
                (
                    row_rect.x1
                    - font_metrics.text_length(str(page_number), fontsize=font_size),
                    baseline,
                ),
                str(page_number),
                fontsize=font_size,
                fontfile=sans_regular,
                fontname=f"plex-sans-toc-page-{column}",
            )
            if target:
                links.append((row_rect, target[0], target[1]))
        return links

    @staticmethod
    def _add_running_header_and_page_number(document) -> None:
        regular_font = str(LessonPdfRenderer._FONT_DIR / "IBMPlexSans-Regular.ttf")
        for page_number, page in enumerate(document, start=1):
            page.draw_line((54, 43), (541, 43), color=(0.15, 0.30, 0.20), width=0.8)
            page.insert_text(
                (54, 32),
                "CLB DUT AI",
                fontsize=9,
                fontfile=regular_font,
                fontname=f"plex-sans-header-regular-{page_number}",
            )
            page.insert_textbox(
                pymupdf.Rect(340, 20, 541, 36),
                "https://lms.dutai.io.vn/",
                fontsize=9,
                align=pymupdf.TEXT_ALIGN_RIGHT,
                fontfile=regular_font,
                fontname=f"plex-sans-url-regular-{page_number}",
            )
            page.draw_line((54, 800), (541, 800), color=(0.15, 0.30, 0.20), width=0.8)
            page.insert_textbox(
                pymupdf.Rect(430, 804, 541, 822),
                f"Trang {page_number}",
                fontsize=9,
                align=pymupdf.TEXT_ALIGN_RIGHT,
                fontfile=regular_font,
                fontname=f"plex-sans-footer-regular-{page_number}",
            )
