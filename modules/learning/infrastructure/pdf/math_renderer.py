from __future__ import annotations

import html
import math
from pathlib import Path
from xml.etree import ElementTree

from ziamath.config import config
from ziamath.zmath import Latex

from modules.learning.application.ports import LessonPdfAssetError

# MuPDF consumes SVG 1.x; expand glyph paths instead of SVG 2 symbol references.
config.svg2 = False


class LessonMathRenderer:
    """Typeset Markdown math into local SVG assets for the PDF story."""

    def __init__(self, archive_dir: Path, max_width: float, max_height: float):
        self._directory = archive_dir / "math"
        self._directory.mkdir()
        self._max_width = max_width
        self._max_height = max_height
        self._cache: dict[tuple[str, bool], str] = {}

    def render(self, tokens, index, _options, _env) -> str:
        token = tokens[index]
        inline = token.type == "math_inline"
        latex = token.content.strip()
        if not latex:
            return ""
        key = (latex, inline)
        if key in self._cache:
            return self._cache[key]

        try:
            equation = Latex(latex, size=10.5 if inline else 12, inline=inline)
            svg = equation.svgxml()
            width = float(svg.attrib["width"])
            height = float(svg.attrib["height"])
            if not all(math.isfinite(value) and value > 0 for value in (width, height)):
                raise ValueError("Invalid equation dimensions")
            scale = min(1.0, self._max_width / width, self._max_height / height)
            filename = f"formula-{len(self._cache) + 1}.svg"
            # Story rasterizes SVG assets; supersample without changing print size.
            svg.set("width", str(width * 4))
            svg.set("height", str(height * 4))
            (self._directory / filename).write_bytes(ElementTree.tostring(svg))
            descent = (equation.getyofst() - equation.margin) * scale
        except Exception as exc:
            raise LessonPdfAssetError(
                "Không thể render công thức toán trong lesson. Hãy kiểm tra cú pháp LaTeX."
            ) from exc

        style = f"width:{width * scale:.3f}pt;height:{height * scale:.3f}pt;"
        if inline:
            style += f"vertical-align:{descent:.3f}pt;"
        image = (
            f'<img class="math-formula" src="math/{filename}" '
            f'alt="{html.escape(latex, quote=True)}" style="{style}" />'
        )
        rendered = image if inline else f'<div class="math-block">{image}</div>\n'
        self._cache[key] = rendered
        return rendered
