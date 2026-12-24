from __future__ import annotations

import asyncio
import base64
import binascii
import html
import io
import re
import tempfile
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

import httpx
import typst
from loguru import logger
from markdown_it import MarkdownIt
from mdit_py_plugins.dollarmath import dollarmath_plugin

from core.config import pdf_settings, s3_settings
from core.storage import IS3Client
from core.storage.keys import image_content_type, storage_key
from modules.learning.application.ports import LessonPdfAssetError
from modules.learning.infrastructure.pdf.markdown_to_typst import (
    ImageAsset,
    build_typst_document,
    convert_latex_to_typst,
)

_MERMAID_THEME_INIT = (
    "%%{init: {'theme': 'base', 'themeVariables': {"
    "'primaryColor': '#f8fafc', "
    "'primaryTextColor': '#1f2937', "
    "'primaryBorderColor': '#94a3b8', "
    "'lineColor': '#059669', "
    "'secondaryColor': '#eef4f0', "
    "'tertiaryColor': '#fef3c7', "
    "'noteBkgColor': '#fef3c7', "
    "'noteBorderColor': '#f59e0b', "
    "'noteTextColor': '#92400e', "
    "'actorBkg': '#f8fafc', "
    "'actorBorder': '#94a3b8', "
    "'actorTextColor': '#1f2937', "
    "'signalColor': '#059669', "
    "'signalTextColor': '#1f2937', "
    "'labelBoxBkgColor': '#ffffff', "
    "'labelBoxBorderColor': '#cbd5e1', "
    "'fontFamily': 'IBM Plex Sans, sans-serif'"
    "}}}%%\n"
)


class LessonPdfRenderer:
    """Render lesson Markdown to a modern technical PDF via Typst."""

    _FONT_DIR = Path(__file__).parent / "fonts" / "ibm-plex"
    _MAX_IMAGES = 40
    _MAX_MERMAID_DIAGRAMS = 20
    _MAX_IMAGE_BYTES = 12 * 1024 * 1024
    _MAX_TOTAL_IMAGE_BYTES = 48 * 1024 * 1024

    def __init__(self, storage: IS3Client) -> None:
        self._storage = storage

    async def render(self, title: str, content_md: str) -> bytes:
        markdown = (
            MarkdownIt("commonmark")
            .enable("table")
            .enable("strikethrough")
            .use(dollarmath_plugin, double_inline=True, allow_labels=False)
        )
        source = self._convert_html_asides(self._convert_html_images(content_md or ""))
        tokens = markdown.parse(source)
        image_sources: list[str] = []
        mermaid_sources: list[str] = []

        for token in tokens:
            if token.type == "inline":
                for child in token.children or []:
                    if child.type == "image":
                        source_url = str(child.attrGet("src") or "")
                        if source_url not in image_sources:
                            image_sources.append(source_url)
            elif token.type == "fence":
                lang = (
                    (token.info or "").strip().split()[0].lower() if token.info else ""
                )
                if lang == "mermaid":
                    diagram = token.content.strip()
                    if diagram and diagram not in mermaid_sources:
                        mermaid_sources.append(diagram)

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
            image_dir = temp_dir / "images"
            image_dir.mkdir(parents=True)

            image_assets, mermaid_assets = await asyncio.gather(
                self._fetch_images(image_sources, image_dir),
                self._render_mermaid_diagrams(
                    mermaid_sources[: self._MAX_MERMAID_DIAGRAMS], image_dir
                ),
            )
            typst_source = build_typst_document(
                title, tokens, image_assets, mermaid_assets=mermaid_assets
            )
            typst_path = temp_dir / "lesson.typ"
            typst_path.write_text(typst_source, encoding="utf-8")

            try:
                return await asyncio.to_thread(
                    self._compile_typst, typst_path, temp_dir
                )
            except typst.TypstError as first_error:
                broken_math = await asyncio.to_thread(
                    self._find_broken_math_expressions, tokens
                )
                if not broken_math:
                    logger.error("Typst compilation failed: {error}", error=first_error)
                    raise RuntimeError(
                        f"Không thể biên dịch PDF bài học: {first_error}"
                    ) from first_error
                typst_source = build_typst_document(
                    title,
                    tokens,
                    image_assets,
                    mermaid_assets=mermaid_assets,
                    fallback_math=broken_math,
                )
                typst_path.write_text(typst_source, encoding="utf-8")
                try:
                    return await asyncio.to_thread(
                        self._compile_typst, typst_path, temp_dir
                    )
                except typst.TypstError as retry_error:
                    logger.error(
                        "Typst compilation failed after math fallback: {error}",
                        error=retry_error,
                    )
                    raise RuntimeError(
                        f"Không thể biên dịch PDF bài học: {retry_error}"
                    ) from retry_error

    def _compile_typst(self, typst_path: Path, root_dir: Path) -> bytes:
        pdf_bytes = typst.compile(
            str(typst_path),
            root=str(root_dir),
            font_paths=[str(self._FONT_DIR)],
        )
        if not isinstance(pdf_bytes, bytes):
            raise RuntimeError("Typst không trả về dữ liệu PDF hợp lệ.")
        return pdf_bytes

    @staticmethod
    def _find_broken_math_expressions(tokens: list) -> set[str]:
        unique_math: list[tuple[str, bool]] = []
        seen: set[str] = set()
        for token in tokens:
            if token.type == "math_block":
                expr = token.content.strip()
                if expr and expr not in seen:
                    seen.add(expr)
                    unique_math.append((expr, True))
            elif token.type == "inline":
                for child in token.children or []:
                    if child.type in {"math_inline", "math_inline_double"}:
                        expr = child.content.strip()
                        if expr and expr not in seen:
                            seen.add(expr)
                            unique_math.append(
                                (expr, child.type == "math_inline_double")
                            )
        broken: set[str] = set()
        for expr, display in unique_math:
            snippet = convert_latex_to_typst(expr, display=display)
            try:
                typst.compile(snippet.encode("utf-8"))
            except typst.TypstError as exc:
                logger.warning(
                    "Typst math fallback triggered for expression={expr!r} | converted={converted!r} | error={error}",
                    expr=expr,
                    converted=snippet.strip(),
                    error=exc,
                )
                broken.add(expr)
        return broken

    @staticmethod
    def _font_names() -> tuple[str, ...]:
        return (
            "IBMPlexSerif-Regular.ttf",
            "IBMPlexSerif-SemiBold.ttf",
            "IBMPlexSerif-Bold.ttf",
            "IBMPlexSerif-Italic.ttf",
            "IBMPlexSerif-SemiBoldItalic.ttf",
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
    def _convert_html_images(content: str) -> str:
        image_tag = re.compile(r"<img\b[^>]*>", re.IGNORECASE | re.DOTALL)
        attribute = re.compile(r"([\w:-]+)\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))")

        def replace(match: re.Match[str]) -> str:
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
    def _convert_html_asides(content: str) -> str:
        """Convert <aside>...</aside> callout blocks into Markdown blockquotes."""
        if "<aside" not in content.lower():
            return content

        aside_re = re.compile(r"<aside\b[^>]*>(.*?)</aside>", re.IGNORECASE | re.DOTALL)
        fence_re = re.compile(r"^[ \t]*(`{3,}|~{3,})")

        # Split around fenced code blocks so <aside> inside code samples is untouched.
        lines = content.splitlines(keepends=True)
        segments: list[tuple[bool, str]] = []
        buf: list[str] = []
        in_fence = False
        fence_char = ""
        fence_len = 0

        for line in lines:
            match = fence_re.match(line)
            if not in_fence and match:
                if buf:
                    segments.append((False, "".join(buf)))
                    buf = []
                in_fence = True
                fence_char = match.group(1)[0]
                fence_len = len(match.group(1))
                buf.append(line)
            elif (
                in_fence
                and match
                and match.group(1)[0] == fence_char
                and len(match.group(1)) >= fence_len
            ):
                buf.append(line)
                segments.append((True, "".join(buf)))
                buf = []
                in_fence = False
            else:
                buf.append(line)
        if buf:
            segments.append((in_fence, "".join(buf)))

        def replace_aside(match: re.Match[str]) -> str:
            inner = match.group(1).strip()
            if not inner:
                return ""
            quoted = "\n".join(
                f"> {ln}" if ln.strip() else ">" for ln in inner.splitlines()
            )
            return f"\n\n{quoted}\n\n"

        return "".join(
            seg if is_code else aside_re.sub(replace_aside, seg)
            for is_code, seg in segments
        )

    @staticmethod
    def _apply_mermaid_theme(diagram: str) -> str:
        stripped = diagram.lstrip()
        if stripped.startswith(("%%{", "---")):
            return diagram
        return _MERMAID_THEME_INIT + diagram

    async def _render_mermaid_diagrams(
        self, diagrams: list[str], image_dir: Path
    ) -> dict[str, ImageAsset]:
        if not diagrams:
            return {}
        kroki_base = (pdf_settings.kroki_api_url or "").strip().rstrip("/")
        if not kroki_base:
            logger.warning(
                "Skipping {count} Mermaid diagram(s): KROKI_API_URL is not configured.",
                count=len(diagrams),
            )
            return {}

        endpoint = f"{kroki_base}/mermaid/png"
        timeout = httpx.Timeout(pdf_settings.kroki_timeout_seconds, connect=5.0)
        semaphore = asyncio.Semaphore(4)

        async with httpx.AsyncClient(
            timeout=timeout,
            headers={"User-Agent": "DUT-AI-Lesson-PDF/1.0"},
        ) as client:

            async def render_one(index: int, diagram: str) -> ImageAsset | None:
                async with semaphore:
                    try:
                        payload = self._apply_mermaid_theme(diagram).encode("utf-8")
                        response = await client.post(
                            endpoint,
                            content=payload,
                            headers={"Content-Type": "text/plain; charset=utf-8"},
                        )
                        response.raise_for_status()
                        data, _, dims = self._normalize_image(
                            response.content, "image/png"
                        )
                        filename = f"mermaid-{index + 1}.png"
                        (image_dir / filename).write_bytes(data)
                        return ImageAsset(
                            relative_path=f"images/{filename}",
                            width=dims[0],
                            height=dims[1],
                        )
                    except Exception as exc:
                        logger.warning(
                            "Kroki Mermaid render failed (diagram {index}): url={url} | error={error!r}",
                            index=index + 1,
                            url=endpoint,
                            error=exc,
                        )
                        return None

            results = await asyncio.gather(
                *(render_one(index, diagram) for index, diagram in enumerate(diagrams))
            )

        return {
            diagram: asset
            for diagram, asset in zip(diagrams, results, strict=True)
            if asset is not None
        }

    async def _fetch_images(
        self, sources: list[str], image_dir: Path
    ) -> dict[str, ImageAsset]:
        if not sources:
            return {}
        timeout = httpx.Timeout(12.0, connect=5.0)
        semaphore = asyncio.Semaphore(4)
        total_bytes = 0
        total_bytes_lock = asyncio.Lock()
        async with httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=True,
            headers={"User-Agent": "DUT-AI-Lesson-PDF/1.0"},
        ) as client:

            async def fetch_to_archive(index: int, source: str) -> ImageAsset:
                nonlocal total_bytes
                async with semaphore:
                    data, media_type, dims = await self._fetch_one_image(client, source)
                    async with total_bytes_lock:
                        if total_bytes + len(data) > self._MAX_TOTAL_IMAGE_BYTES:
                            raise LessonPdfAssetError(
                                "Tổng dung lượng ảnh trong lesson vượt quá 48 MB."
                            )
                        total_bytes += len(data)
                    filename = (
                        f"image-{index + 1}{self._image_suffix(media_type, source)}"
                    )
                    (image_dir / filename).write_bytes(data)
                    return ImageAsset(
                        relative_path=f"images/{filename}",
                        width=dims[0],
                        height=dims[1],
                    )

            results = await asyncio.gather(
                *(
                    fetch_to_archive(index, source)
                    for index, source in enumerate(sources)
                ),
                return_exceptions=True,
            )

        output: dict[str, ImageAsset] = {}
        for index, (source, result) in enumerate(zip(sources, results, strict=True)):
            if isinstance(result, BaseException):
                logger.warning(
                    "Lesson PDF image fetch failed (image {index}): url={url} | error={error!r}",
                    index=index + 1,
                    url=source,
                    error=result,
                )
                raise LessonPdfAssetError(
                    f"Không thể tải ảnh trong nội dung lesson (ảnh {index + 1})."
                ) from result
            output[source] = result
        return output

    async def _fetch_one_image(
        self,
        client: httpx.AsyncClient,
        source: str,
    ) -> tuple[bytes, str, tuple[int | None, int | None]]:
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
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
            raise LessonPdfAssetError("URL ảnh trong lesson không hợp lệ.")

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
    def _normalize_image(
        data: bytes, media_type: str
    ) -> tuple[bytes, str, tuple[int | None, int | None]]:
        if media_type == "image/svg+xml" or data.lstrip().startswith(b"<svg"):
            return data, "image/svg+xml", (None, None)
        try:
            from PIL import Image

            with Image.open(io.BytesIO(data)) as image:
                image.load()
                dims = (image.width, image.height)
                if image.format == "JPEG" and image.mode in {"RGB", "L"}:
                    return data, "image/jpeg", dims
                output = io.BytesIO()
                image.convert("RGBA" if "A" in image.getbands() else "RGB").save(
                    output, format="PNG"
                )
                return output.getvalue(), "image/png", dims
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
