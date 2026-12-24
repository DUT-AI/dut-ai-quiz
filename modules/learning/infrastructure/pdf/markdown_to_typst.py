from __future__ import annotations

import re
from dataclasses import dataclass

import tex2typst
from markdown_it.token import Token

_TYPST_ESCAPE_RE = re.compile(r"([\\#$*_`<>@\[\]~/=+])")
_CALLOUT_RE = re.compile(
    r"^[ \t]*\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION|INFO)\][ \t]*(.*)$",
    re.IGNORECASE,
)
_FILENAME_ALT_RE = re.compile(
    r"[^/\\\r\n]+\.(?:png|jpe?g|gif|webp|svg|avif|bmp|tiff?|ico)",
    re.IGNORECASE,
)
_TABLE_CAPTION_RE = re.compile(r"^(?:Bảng|Table)\s*(?:\d+|[:.])", re.IGNORECASE)
_HEADING_NUM_PREFIX_RE = re.compile(r"^\s*(?:\d+\.\d+(?:\.\d+)*\.?|\d+\.)\s+")


@dataclass(frozen=True)
class ImageAsset:
    """Resolved local image file inside the Typst compilation root."""

    relative_path: str
    width: int | None = None
    height: int | None = None


def typst_str(value: str) -> str:
    """Encode a Python string as a safe Typst double-quoted string literal."""
    escaped = (
        value.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\r\n", "\n")
        .replace("\r", "\n")
        .replace("\n", "\\n")
    )
    return f'"{escaped}"'


def escape_typst_text(text: str) -> str:
    """Escape plain text for Typst markup mode."""
    return _TYPST_ESCAPE_RE.sub(r"\\\1", text)


_LATEX_BIG_DELIM_RE = re.compile(r"\\(?:Bigg?|bigg?)[lr]?(?=[\s()\[\]{}|\\.])")
_TYPST_CIRCLE_MODIFIER_RE = re.compile(
    r"\b(plus|minus|times|dot|slash|ast|eq|gt|lt)\.circle\b"
)
_EXTENSIBLE_ARROW_MAP = {
    "xrightarrow": "->",
    "xleftarrow": "<-",
    "xleftrightarrow": "<->",
    "xRightarrow": "=>",
    "xLeftarrow": "<=",
    "xLeftrightarrow": "<=>",
    "xmapsto": "|->",
}
_EXTENSIBLE_ARROW_RE = re.compile(
    r"\\(" + "|".join(_EXTENSIBLE_ARROW_MAP) + r")(?![A-Za-z])"
)


def _consume_balanced(
    text: str, start: int, open_ch: str, close_ch: str
) -> tuple[str, int] | None:
    if start >= len(text) or text[start] != open_ch:
        return None
    depth = 0
    idx = start
    while idx < len(text):
        ch = text[idx]
        if ch == "\\" and idx + 1 < len(text):
            idx += 2
            continue
        if ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return text[start + 1 : idx], idx + 1
        idx += 1
    return None


def _extract_extensible_arrows(expression: str) -> tuple[str, dict[str, str]]:
    """Replace LaTeX extensible arrow macros with placeholders before tex2typst."""
    placeholders: dict[str, str] = {}
    out: list[str] = []
    pos = 0
    length = len(expression)

    while pos < length:
        match = _EXTENSIBLE_ARROW_RE.search(expression, pos)
        if not match:
            out.append(expression[pos:])
            break

        out.append(expression[pos : match.start()])
        arrow_symbol = _EXTENSIBLE_ARROW_MAP[match.group(1)]
        cursor = match.end()

        while cursor < length and expression[cursor].isspace():
            cursor += 1
        below = ""
        below_group = _consume_balanced(expression, cursor, "[", "]")
        if below_group is not None:
            below, cursor = below_group

        while cursor < length and expression[cursor].isspace():
            cursor += 1
        above_group = _consume_balanced(expression, cursor, "{", "}")
        if above_group is None:
            out.append(expression[match.start() : match.end()])
            pos = match.end()
            continue

        above, cursor = above_group
        typst_arrow = f"stretch({arrow_symbol})"
        if below.strip():
            below_typst = _convert_latex_expr(below)
            if below_typst:
                typst_arrow += f"_({below_typst})"
        if above.strip():
            above_typst = _convert_latex_expr(above)
            if above_typst:
                typst_arrow += f"^({above_typst})"

        token = f"__XARROW{len(placeholders)}__"
        placeholders[f'"{token}"'] = typst_arrow
        out.append(f"\\text{{{token}}}")
        pos = cursor

    return "".join(out), placeholders


def _preprocess_latex(expression: str) -> str:
    expr = expression.strip()
    expr = _LATEX_BIG_DELIM_RE.sub("", expr)
    replacements = (
        (r"\bm{", r"\boldsymbol{"),
        (r"\lvert", "|"),
        (r"\rvert", "|"),
        (r"\lVert", r"\|"),
        (r"\rVert", r"\|"),
        (r"\middle|", "|"),
        (r"\hdots", r"\ldots"),
        (r"\impliedby", r"\Longleftarrow"),
        (r"\owns", r"\ni"),
        (r"\stackrel", r"\overset"),
    )
    for old, new in replacements:
        expr = expr.replace(old, new)
    return expr


def _patch_typst_math(converted: str) -> str:
    # Typst 0.14+ renamed operator `.circle` modifiers (e.g. `times.circle`) to `.o`.
    patched = _TYPST_CIRCLE_MODIFIER_RE.sub(r"\1.o", converted)
    # Escape any stray unescaped `$` that would prematurely close Typst math mode.
    return re.sub(r"(?<!\\)\$", r"\\$", patched)


def _convert_latex_expr(expression: str) -> str:
    cleaned = expression.strip()
    if not cleaned:
        return ""
    preprocessed = _preprocess_latex(cleaned)
    rewritten, arrow_placeholders = _extract_extensible_arrows(preprocessed)
    converted = tex2typst.tex2typst(
        rewritten,
        non_strict=True,
        frac_to_slash=False,
    ).strip()
    if not converted:
        return ""
    patched = _patch_typst_math(converted)
    for placeholder, replacement in arrow_placeholders.items():
        patched = patched.replace(placeholder, replacement)
    return patched


def convert_latex_to_typst(
    expression: str, *, display: bool, force_fallback: bool = False
) -> str:
    """Convert a LaTeX math expression into native Typst math markup."""
    cleaned = expression.strip()
    if not cleaned:
        return ""
    patched = ""
    if not force_fallback:
        try:
            patched = _convert_latex_expr(cleaned)
        except Exception:
            patched = ""

    if not patched:
        fallback = escape_typst_text(cleaned)
        if display:
            return (
                f"\n#block(width: 100%, inset: (y: 4pt), align(center)[{fallback}])\n"
            )
        return fallback

    if display:
        return f"\n$ {patched} $\n"
    return f"${patched}$"


def build_typst_document(
    title: str,
    tokens: list[Token],
    image_assets: dict[str, ImageAsset],
    mermaid_assets: dict[str, ImageAsset] | None = None,
    fallback_math: set[str] | None = None,
) -> str:
    """Render parsed markdown-it tokens into a complete styled Typst document."""
    body = _MarkdownTypstEmitter(
        tokens,
        image_assets,
        mermaid_assets or {},
        fallback_math or set(),
    ).emit()
    safe_title = typst_str(title.strip() or "Tài liệu học tập")
    return _TYPST_PREAMBLE.replace("__LESSON_TITLE__", safe_title) + "\n" + body + "\n"


class _MarkdownTypstEmitter:
    """Walk markdown-it token stream and emit clean Typst markup."""

    def __init__(
        self,
        tokens: list[Token],
        image_assets: dict[str, ImageAsset],
        mermaid_assets: dict[str, ImageAsset],
        fallback_math: set[str],
    ) -> None:
        self._tokens = tokens
        self._images = image_assets
        self._mermaid_assets = mermaid_assets
        self._fallback_math = fallback_math
        self._table_caption_indices = self._find_table_caption_indices()

    def _find_table_caption_indices(self) -> set[int]:
        indices: set[int] = set()
        for index, token in enumerate(self._tokens):
            if token.type != "table_open" or index < 3:
                continue
            p_open, inline, p_close = self._tokens[index - 3 : index]
            if (
                p_open.type == "paragraph_open"
                and inline.type == "inline"
                and p_close.type == "paragraph_close"
            ):
                text = re.sub(r"^[*_~]+|[*_~]+$", "", inline.content.strip()).strip()
                if _TABLE_CAPTION_RE.match(text):
                    indices.add(index - 3)
        return indices

    def emit(self) -> str:
        parts, _ = self._emit_blocks(0, len(self._tokens))
        return "\n\n".join(part for part in parts if part.strip())

    def _emit_blocks(
        self,
        start: int,
        end: int,
        stop_type: str | None = None,
    ) -> tuple[list[str], int]:
        parts: list[str] = []
        index = start
        while index < end:
            token = self._tokens[index]
            if stop_type and token.type == stop_type:
                return parts, index + 1

            if token.type == "heading_open":
                level = int(token.tag[1:])
                inline = self._tokens[index + 1]
                heading_text = self._emit_heading_inline(inline.children or [])
                parts.append(f"{'=' * level} {heading_text}")
                index += 3
            elif token.type == "paragraph_open":
                inline = self._tokens[index + 1]
                content = self._emit_inline(inline.children or [])
                if index in self._table_caption_indices:
                    parts.append(f"#lesson-table-caption[{content}]")
                elif content.strip():
                    parts.append(content)
                index += 3
            elif token.type in {"fence", "code_block"}:
                lang = (token.info or "").strip().split()[0] if token.info else ""
                code = token.content.rstrip("\n")
                mermaid_asset = (
                    self._mermaid_assets.get(code.strip())
                    if lang.lower() == "mermaid"
                    else None
                )
                if mermaid_asset is not None:
                    parts.append(self._emit_mermaid(mermaid_asset))
                else:
                    parts.append(
                        f"#lesson-code(lang: {typst_str(lang)}, {typst_str(code)})"
                    )
                index += 1
            elif token.type == "math_block":
                expr = token.content.strip()
                parts.append(
                    convert_latex_to_typst(
                        token.content,
                        display=True,
                        force_fallback=expr in self._fallback_math,
                    )
                )
                index += 1
            elif token.type == "blockquote_open":
                block_markup, index = self._emit_blockquote(index + 1, end)
                parts.append(block_markup)
            elif token.type in {"bullet_list_open", "ordered_list_open"}:
                list_markup, index = self._emit_list(
                    index,
                    end,
                    ordered=(token.type == "ordered_list_open"),
                )
                parts.append(list_markup)
            elif token.type == "table_open":
                has_caption = (index - 3) in self._table_caption_indices
                table_markup, index = self._emit_table(
                    index + 1, end, has_caption=has_caption
                )
                parts.append(table_markup)
            elif token.type == "hr":
                parts.append("#lesson-hr()")
                index += 1
            elif token.type == "html_block":
                # Ignore raw HTML blocks (HTML <img> tags were already converted).
                index += 1
            else:
                index += 1

        return parts, index

    def _emit_blockquote(self, start: int, end: int) -> tuple[str, int]:
        kind = "quote"
        title = ""
        body_start = start
        leading_part = ""

        if (
            start + 2 < end
            and self._tokens[start].type == "paragraph_open"
            and self._tokens[start + 1].type == "inline"
            and self._tokens[start + 2].type == "paragraph_close"
        ):
            first_inline = self._tokens[start + 1]
            first_line = first_inline.content.split("\n", 1)[0]
            match = _CALLOUT_RE.match(first_line)
            if match:
                kind = match.group(1).lower()
                title = match.group(2).strip()
                body_start = start + 3
                children = first_inline.children or []
                break_idx = next(
                    (
                        idx
                        for idx, child in enumerate(children)
                        if child.type in {"softbreak", "hardbreak"}
                    ),
                    None,
                )
                if break_idx is not None:
                    leading_part = self._emit_inline(children[break_idx + 1 :]).strip()

        inner_parts, next_index = self._emit_blocks(
            body_start, end, stop_type="blockquote_close"
        )
        if leading_part:
            inner_parts = [leading_part, *inner_parts]

        body = "\n\n".join(part for part in inner_parts if part.strip())
        return (
            f"#lesson-callout(kind: {typst_str(kind)}, title: {typst_str(title)})[\n"
            f"{body}\n"
            "]"
        ), next_index

    def _emit_list(self, start: int, end: int, *, ordered: bool) -> tuple[str, int]:
        close_type = "ordered_list_close" if ordered else "bullet_list_close"
        open_token = self._tokens[start]
        start_num = open_token.attrGet("start")
        items: list[str] = []
        index = start + 1

        while index < end:
            token = self._tokens[index]
            if token.type == close_type:
                index += 1
                break
            if token.type == "list_item_open":
                item_parts, index = self._emit_blocks(
                    index + 1, end, stop_type="list_item_close"
                )
                item_body = "\n\n".join(part for part in item_parts if part.strip())
                items.append(f"[{item_body}]")
            else:
                index += 1

        if not items:
            return "", index

        joined_items = ",\n  ".join(items)
        if ordered:
            start_arg = f"start: {int(start_num)}, " if start_num else ""
            return f"#enum({start_arg}tight: false,\n  {joined_items}\n)", index
        return f"#list(tight: false,\n  {joined_items}\n)", index

    def _emit_table(
        self, start: int, end: int, *, has_caption: bool = False
    ) -> tuple[str, int]:
        headers: list[str] = []
        alignments: list[str] = []
        rows: list[list[str]] = []
        in_head = False
        current_row: list[str] = []
        index = start

        while index < end:
            token = self._tokens[index]
            if token.type == "table_close":
                index += 1
                break
            if token.type == "thead_open":
                in_head = True
                index += 1
            elif token.type == "thead_close":
                in_head = False
                index += 1
            elif token.type == "tr_open":
                current_row = []
                index += 1
            elif token.type == "tr_close":
                if in_head:
                    headers = current_row
                else:
                    rows.append(current_row)
                index += 1
            elif token.type in {"th_open", "td_open"}:
                if in_head:
                    style = str(token.attrGet("style") or "")
                    if "right" in style:
                        alignments.append("right")
                    elif "center" in style:
                        alignments.append("center")
                    else:
                        alignments.append("left")
                inline = self._tokens[index + 1]
                cell_content = self._emit_inline(inline.children or [])
                current_row.append(cell_content)
                index += 3
            else:
                index += 1

        col_count = max(
            len(headers),
            max((len(row) for row in rows), default=0),
            1,
        )
        while len(alignments) < col_count:
            alignments.append("left")

        align_tuple = ", ".join(alignments[:col_count])
        col_tuple = ", ".join(["auto"] * col_count)

        above_arg = "4pt" if has_caption else "14pt"
        lines = [
            "#lesson-table(",
            f"  above: {above_arg},",
            f"  columns: ({col_tuple}),",
            f"  align: ({align_tuple}),",
        ]
        if headers:
            padded_headers = headers + [""] * (col_count - len(headers))
            header_cells = ", ".join(f"[{cell}]" for cell in padded_headers[:col_count])
            lines.append(f"  table.header({header_cells}),")
        for row in rows:
            padded = row + [""] * (col_count - len(row))
            row_cells = ", ".join(f"[{cell}]" for cell in padded[:col_count])
            lines.append(f"  {row_cells},")
        lines.append(")")
        return "\n".join(lines), index

    def _emit_heading_inline(self, children: list[Token]) -> str:
        # Strip redundant **bold** wrappers inside headings so headings and TOC
        # entries always keep a uniform font weight across the same level.
        cleaned = [
            token
            for token in children
            if token.type not in {"strong_open", "strong_close"}
        ]
        if cleaned and cleaned[0].type == "text":
            stripped = _HEADING_NUM_PREFIX_RE.sub("", cleaned[0].content, count=1)
            if stripped != cleaned[0].content:
                first = Token(cleaned[0].type, cleaned[0].tag, cleaned[0].nesting)
                first.content = stripped
                cleaned = [first, *cleaned[1:]]
        return self._emit_inline(cleaned)

    def _emit_inline(self, children: list[Token]) -> str:
        out: list[str] = []
        index = 0
        total = len(children)

        while index < total:
            token = children[index]
            t = token.type

            if t == "text":
                out.append(escape_typst_text(token.content))
                index += 1
            elif t == "code_inline":
                out.append(f"#raw({typst_str(token.content)}, block: false)")
                index += 1
            elif t == "softbreak":
                out.append(" ")
                index += 1
            elif t == "hardbreak":
                out.append(" \\\n")
                index += 1
            elif t == "math_inline":
                expr = token.content.strip()
                out.append(
                    convert_latex_to_typst(
                        token.content,
                        display=False,
                        force_fallback=expr in self._fallback_math,
                    )
                )
                index += 1
            elif t == "math_inline_double":
                expr = token.content.strip()
                out.append(
                    convert_latex_to_typst(
                        token.content,
                        display=True,
                        force_fallback=expr in self._fallback_math,
                    )
                )
                index += 1
            elif t == "strong_open":
                inner, index = self._emit_inline_until(
                    children, index + 1, "strong_close"
                )
                out.append(f"#strong[{inner}]")
            elif t == "em_open":
                inner, index = self._emit_inline_until(children, index + 1, "em_close")
                out.append(f"#emph[{inner}]")
            elif t == "s_open":
                inner, index = self._emit_inline_until(children, index + 1, "s_close")
                out.append(f"#strike[{inner}]")
            elif t == "link_open":
                href = str(token.attrGet("href") or "").strip()
                inner, index = self._emit_inline_until(
                    children, index + 1, "link_close"
                )
                if href and href.startswith(("http://", "https://", "mailto:")):
                    out.append(f"#link({typst_str(href)})[{inner}]")
                else:
                    out.append(inner)
            elif t == "image":
                out.append(self._emit_image(token))
                index += 1
            elif t == "html_inline":
                if token.content.strip().lower() in {"<br>", "<br/>", "<br />"}:
                    out.append(" \\\n")
                index += 1
            else:
                if token.content:
                    out.append(escape_typst_text(token.content))
                index += 1

        return "".join(out)

    def _emit_inline_until(
        self, children: list[Token], start: int, close_type: str
    ) -> tuple[str, int]:
        depth = 0
        open_type = close_type.replace("_close", "_open")
        collected: list[Token] = []
        index = start

        while index < len(children):
            token = children[index]
            if token.type == open_type:
                depth += 1
            elif token.type == close_type:
                if depth == 0:
                    return self._emit_inline(collected), index + 1
                depth -= 1
            collected.append(token)
            index += 1

        return self._emit_inline(collected), index

    def _emit_image(self, token: Token) -> str:
        source_url = str(token.attrGet("src") or "")
        asset = self._images.get(source_url)
        if not asset:
            return ""

        alt_text = (token.content or str(token.attrGet("alt") or "")).strip()
        if not alt_text and token.children:
            alt_text = "".join(child.content for child in token.children).strip()

        caption = (
            escape_typst_text(alt_text)
            if alt_text and not _FILENAME_ALT_RE.fullmatch(alt_text)
            else ""
        )

        size_args = self._image_size_args(asset, max_height_mm=130)
        path_lit = typst_str(asset.relative_path)
        if caption:
            return (
                f'\n#lesson-figure(image({path_lit}, {size_args}, fit: "contain"), '
                f"caption: [{caption}])\n"
            )
        return (
            f'\n#lesson-figure(image({path_lit}, {size_args}, fit: "contain"), '
            "caption: none)\n"
        )

    def _emit_mermaid(self, asset: ImageAsset) -> str:
        size_args = self._image_size_args(asset, max_height_mm=150, max_width_mm=158.0)
        path_lit = typst_str(asset.relative_path)
        return f'#lesson-mermaid-figure(image({path_lit}, {size_args}, fit: "contain"))'

    @staticmethod
    def _image_size_args(
        asset: ImageAsset, *, max_height_mm: int, max_width_mm: float = 165.0
    ) -> str:
        # Preserve natural relative size (at 96 CSS DPI) without upscaling small images;
        # only scale down if the image exceeds the page content box or max height.
        if asset.width and asset.height:
            natural_w_mm = asset.width * 25.4 / 96.0
            natural_h_mm = asset.height * 25.4 / 96.0
            scale = min(
                1.0,
                max_width_mm / natural_w_mm,
                max_height_mm / natural_h_mm,
            )
            target_w_mm = max(12.0, natural_w_mm * scale)
            return f"width: {target_w_mm:.1f}mm"
        return "width: auto"


_TYPST_PREAMBLE = r"""
#let brand = rgb("#111111")
#let brand-dark = rgb("#000000")
#let brand-tint = rgb("#f3f4f6")
#let ink = rgb("#111111")
#let muted = rgb("#555555")
#let border = rgb("#d4d4d8")
#let surface = rgb("#F6F8FA")

#let lesson-title = __LESSON_TITLE__

#set document(title: lesson-title, author: "CLB DUT AI")

// Văn bản chính: IBM Plex Serif 10.5pt, line-height ~1.45, căn lề trái
#set text(
  font: ("IBM Plex Serif", "IBM Plex Sans"),
  size: 10.5pt,
  fill: ink,
  lang: "vi",
)

// Giảm weight chữ in đậm (**...**) từ Bold (700) xuống SemiBold (600) cho cân mắt hơn
#show strong: it => text(font: ("IBM Plex Serif SmBld", "IBM Plex Sans SmBld"), weight: "regular", it.body)

#set par(
  leading: 0.75em,
  spacing: 1.0em,
  justify: false,
)

#set math.equation(numbering: none)
#show math.equation.where(block: true): set block(
  above: 11pt,
  below: 11pt,
  breakable: false,
)

// Inline code: IBM Plex Mono 9.5pt, tắt ligatures, căn thẳng baseline
#show raw.where(block: false): it => box(
  fill: rgb("#f3f4f6"),
  inset: (x: 3.5pt, y: 0pt),
  outset: (y: 2pt),
  radius: 2.5pt,
  text(
    font: "IBM Plex Mono",
    weight: "semibold",
    size: 9.5pt,
    ligatures: false,
    fill: brand-dark,
    it,
  ),
)

// Styled links
#show link: it => text(fill: brand, underline(stroke: 0.4pt + brand.lighten(45%), offset: 2pt, it))

// Tự động đánh số chương/mục: 1., 1.1, 1.2, 1.2.1, ...
#set heading(numbering: (..nums) => {
  let arr = nums.pos()
  if arr.len() == 1 {
    str(arr.at(0)) + "."
  } else {
    arr.map(str).join(".")
  }
})

#let heading-content(it) = {
  if it.numbering != none {
    [#counter(heading).display(it.numbering)#h(0.45em)#it.body]
  } else {
    it.body
  }
}

// Heading 1 (Chương): IBM Plex Sans SemiBold 20pt, line-height 1.2, luôn bắt đầu ở trang mới
#show heading.where(level: 1): it => {
  pagebreak(weak: true)
  block(
    width: 100%,
    above: 0pt,
    below: 12pt,
    stroke: (bottom: 1.2pt + brand.lighten(55%)),
    inset: (bottom: 6pt),
    sticky: true,
    {
      set par(leading: 0.50em)
      text(font: "IBM Plex Sans SmBld", weight: "regular", size: 20pt, fill: brand-dark, heading-content(it))
    },
  )
}

// Heading 2 (Mục lớn): IBM Plex Sans SemiBold 14pt, line-height 1.3, trên 20pt, dưới 14pt
#show heading.where(level: 2): it => {
  block(
    above: 20pt,
    below: 14pt,
    sticky: true,
    {
      set par(leading: 0.60em)
      text(font: "IBM Plex Sans SmBld", weight: "regular", size: 14pt, fill: brand-dark, heading-content(it))
    },
  )
}

// Heading 3 (Mục nhỏ): IBM Plex Sans Medium 11.5pt, line-height 1.3, trên 14pt, dưới 11pt
#show heading.where(level: 3): it => {
  block(
    above: 14pt,
    below: 11pt,
    sticky: true,
    {
      set par(leading: 0.60em)
      text(font: "IBM Plex Sans Medm", weight: "regular", size: 11.5pt, fill: brand-dark, heading-content(it))
    },
  )
}

#show heading.where(level: 4): it => {
  block(
    above: 12pt,
    below: 9pt,
    sticky: true,
    {
      set par(leading: 0.60em)
      text(font: "IBM Plex Sans Medm", weight: "regular", size: 10.5pt, fill: brand-dark, heading-content(it))
    },
  )
}

#set list(
  indent: 1.1em,
  body-indent: 0.55em,
  spacing: 0.65em,
  marker: (
    text(font: "IBM Plex Sans", size: 13pt, fill: brand, "•"),
    text(font: "IBM Plex Sans", size: 12pt, fill: brand, "◦"),
  ),
)
#set enum(indent: 1.1em, body-indent: 0.55em, spacing: 0.65em)

// Code block: IBM Plex Mono 9pt, line-height 1.35, nền #F6F8FA, tắt ligatures
#let lesson-code(lang: "", code) = {
  let label = if lang != "" { upper(lang) } else { "CODE" }
  let raw-lang = if lang != "" { lang } else { none }
  block(
    width: 100%,
    above: 14pt,
    below: 0pt,
    fill: brand-tint,
    inset: (x: 10pt, y: 4.5pt),
    stroke: 0.75pt + border,
    radius: (top: 5pt),
    sticky: true,
    text(
      font: "IBM Plex Mono",
      weight: "bold",
      size: 7.5pt,
      tracking: 0.06em,
      ligatures: false,
      fill: brand,
      label,
    ),
  )
  block(
    width: 100%,
    above: 0pt,
    below: 12pt,
    fill: surface,
    inset: (x: 10pt, y: 8pt),
    stroke: (
      left: 0.75pt + border,
      right: 0.75pt + border,
      bottom: 0.75pt + border,
    ),
    radius: (bottom: 5pt),
    breakable: true,
    {
      set text(font: "IBM Plex Mono", size: 9pt, ligatures: false, fill: ink)
      set par(leading: 0.65em)
      raw(code, block: true, lang: raw-lang)
    },
  )
}

// Technical callout box (blockquotes + [!NOTE]/[!TIP]/[!WARNING]/[!IMPORTANT])
#let lesson-callout(kind: "quote", title: "", body) = {
  let palette = (
    quote:     (accent: rgb("#18181b"), bg: rgb("#f3f4f6"), border-c: rgb("#d4d4d8"), default-title: ""),
    note:      (accent: rgb("#1d4ed8"), bg: rgb("#eff6ff"), border-c: rgb("#bfdbfe"), default-title: "LƯU Ý"),
    info:      (accent: rgb("#1d4ed8"), bg: rgb("#eff6ff"), border-c: rgb("#bfdbfe"), default-title: "THÔNG TIN"),
    tip:       (accent: rgb("#18181b"), bg: rgb("#f3f4f6"), border-c: rgb("#d4d4d8"), default-title: "MẸO"),
    important: (accent: rgb("#6d28d9"), bg: rgb("#f5f3ff"), border-c: rgb("#ddd6fe"), default-title: "QUAN TRỌNG"),
    warning:   (accent: rgb("#b45309"), bg: rgb("#fffbeb"), border-c: rgb("#fde68a"), default-title: "CẢNH BÁO"),
    caution:   (accent: rgb("#b91c1c"), bg: rgb("#fef2f2"), border-c: rgb("#fecaca"), default-title: "CHÚ Ý"),
  )
  let cfg = palette.at(kind, default: palette.quote)
  let heading-label = if title != "" { title } else { cfg.default-title }
  block(
    width: 100%,
    above: 14pt,
    below: 12pt,
    fill: cfg.bg,
    stroke: (
      left: 3.5pt + cfg.accent,
      top: 0.5pt + cfg.border-c,
      right: 0.5pt + cfg.border-c,
      bottom: 0.5pt + cfg.border-c,
    ),
    radius: (right: 4pt),
    inset: (x: 12pt, y: 9pt),
    breakable: true,
    [
      #if heading-label != "" [
        #text(
          font: "IBM Plex Sans",
          weight: "bold",
          size: 8.5pt,
          tracking: 0.05em,
          fill: cfg.accent,
          heading-label,
        )
        #v(4pt)
      ]
      #set text(size: 10pt, fill: ink)
      #body
    ],
  )
}

// Modern table styling with zebra rows & repeating header
#let lesson-table(above: 14pt, columns: auto, align: left, ..cells) = {
  block(
    width: 100%,
    above: above,
    below: 12pt,
    breakable: true,
    table(
      columns: columns,
      align: align,
      inset: (x: 8pt, y: 5.5pt),
      stroke: (x, y) => (
        top: if y == 0 { 1pt + brand } else { 0.45pt + border },
        bottom: if y == 0 { 0.9pt + brand.lighten(30%) } else { 0.45pt + border },
        left: none,
        right: none,
      ),
      fill: (_, y) => if y == 0 {
        brand-tint
      } else if calc.odd(y) {
        white
      } else {
        rgb("#fafafa")
      },
      ..cells,
    ),
  )
}

// Chú thích bảng: IBM Plex Sans Italic 9pt, line-height 1.3, màu #555555, đặt trên bảng
#let lesson-table-caption(body) = {
  block(
    width: 100%,
    above: 14pt,
    below: 3pt,
    sticky: true,
    {
      set par(leading: 0.60em)
      align(center, text(font: "IBM Plex Sans", style: "italic", size: 9pt, fill: muted, body))
    },
  )
}

// Chú thích ảnh: IBM Plex Sans Italic 9pt, line-height 1.3, màu #555555, đặt dưới ảnh
#let lesson-figure(img, caption: none) = {
  block(
    width: 100%,
    above: 14pt,
    below: 12pt,
    breakable: false,
    align(center)[
      #box(
        radius: 4pt,
        clip: true,
        img,
      )
      #if caption != none [
        #v(4pt)
        #set par(leading: 0.60em)
        #text(font: "IBM Plex Sans", style: "italic", size: 9pt, fill: muted, caption)
      ]
    ],
  )
}

// Mermaid diagram card matching modern technical style
#let lesson-mermaid-figure(img) = {
  block(
    width: 100%,
    above: 14pt,
    below: 12pt,
    radius: 5pt,
    stroke: 0.75pt + border,
    fill: white,
    inset: (x: 10pt, y: 10pt),
    breakable: false,
    align(center, img),
  )
}

#let lesson-hr() = {
  v(6pt)
  line(length: 100%, stroke: 0.6pt + border)
  v(6pt)
}

// ---- Page 1: Modern Technical Cover ----
#page(
  paper: "a4",
  margin: (top: 0pt, bottom: 24mm, left: 22mm, right: 22mm),
  header: none,
  footer: none,
)[
  #place(top + left, dx: -22mm, rect(width: 210mm, height: 6pt, fill: brand))
  #v(58mm)
  #box(
    fill: brand-tint,
    stroke: 0.6pt + brand.lighten(55%),
    radius: 999pt,
    inset: (x: 11pt, y: 4.5pt),
    text(
      font: "IBM Plex Sans",
      weight: "semibold",
      size: 8.5pt,
      tracking: 0.08em,
      fill: brand,
      "CLB DUT AI  •  TÀI LIỆU HỌC TẬP",
    ),
  )
  #v(14pt)
  #text(
    font: "IBM Plex Sans",
    weight: "bold",
    size: 27pt,
    fill: rgb("#111827"),
    hyphenate: false,
    lesson-title,
  )
  #v(16pt)
  #rect(width: 52pt, height: 3pt, radius: 2pt, fill: brand)
  #v(12pt)
  #text(
    font: "IBM Plex Sans",
    size: 11.5pt,
    fill: muted,
    "Tài liệu lưu hành nội bộ — Hệ thống học tập CLB DUT AI",
  )
  #v(1fr)
  #line(length: 100%, stroke: 0.6pt + border)
  #v(6pt)
  #grid(
    columns: (1fr, auto),
    text(font: "IBM Plex Sans", weight: "medium", size: 9pt, fill: brand, "CLB DUT AI"),
    text(font: "IBM Plex Mono", size: 8.5pt, fill: muted, "https://lms.dutai.io.vn"),
  )
]

// ---- Page 2: Table of Contents ----
#page(
  paper: "a4",
  margin: (top: 24mm, bottom: 22mm, left: 20mm, right: 20mm),
  header: none,
  footer: none,
)[
  #set text(font: "IBM Plex Sans")
  #text(weight: "bold", size: 19pt, fill: brand-dark, "Mục lục")
  #v(4pt)
  #rect(width: 36pt, height: 2.5pt, radius: 2pt, fill: brand)
  #v(14pt)
  #show outline.entry.where(level: 1): it => {
    v(6pt, weak: true)
    text(font: "IBM Plex Sans", weight: "regular", size: 10.5pt, fill: brand-dark, it)
  }
  #show outline.entry.where(level: 2): it => {
    text(font: "IBM Plex Sans", weight: "regular", size: 9.5pt, fill: ink, it)
  }
  #show outline.entry.where(level: 3): it => {
    text(font: "IBM Plex Sans", weight: "regular", size: 9pt, fill: muted, it)
  }
  #outline(title: none, indent: 1.4em, depth: 3)
]

// ---- Page 3+: Content Pages ----
#set page(
  paper: "a4",
  margin: (top: 24mm, bottom: 22mm, left: 20mm, right: 20mm),
  header: [
    #set text(font: "IBM Plex Sans", size: 8pt)
    #grid(
      columns: (auto, 1fr),
      align: (left, right),
      text(weight: "semibold", fill: brand, "CLB DUT AI"),
      text(fill: muted, lesson-title),
    )
    #v(-4pt)
    #line(length: 100%, stroke: 0.5pt + border)
  ],
  footer: context [
    #line(length: 100%, stroke: 0.5pt + border)
    #v(-4pt)
    #set text(font: "IBM Plex Sans", size: 8pt, fill: muted)
    #grid(
      columns: (1fr, auto),
      align: (left, right),
      text(font: "IBM Plex Mono", size: 7.8pt, "https://lms.dutai.io.vn"),
      [Trang #counter(page).display("1 / 1", both: true)],
    )
  ],
)
"""
