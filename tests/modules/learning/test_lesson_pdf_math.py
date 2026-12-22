import re
from unittest.mock import Mock

import pymupdf
import pytest
from markdown_it import MarkdownIt
from mdit_py_plugins.dollarmath import dollarmath_plugin

from modules.learning.infrastructure.pdf.lesson_pdf_renderer import LessonPdfRenderer
from modules.learning.infrastructure.pdf.math_renderer import LessonMathRenderer


def _markdown(tmp_path, width=465):
    renderer = LessonMathRenderer(tmp_path, max_width=width, max_height=698)
    markdown = MarkdownIt().use(
        dollarmath_plugin, double_inline=True, allow_labels=False
    )
    for rule in ("math_inline", "math_inline_double", "math_block"):
        markdown.renderer.rules[rule] = renderer.render
    return markdown


@pytest.mark.parametrize(
    "source,display",
    [
        (r"Signal $x(t)$ at time $t$.", False),
        (r"$$ X(f)=\int_{-\infty}^{\infty}x(t)e^{-j2\pi ft}\,dt $$", True),
        ("$$\n\\frac{1}{N}\\sum_{n=0}^{N-1} x[n]\n$$", True),
        (r"- Transform: $$X(f)=\int x(t)\,dt$$", True),
        (r"Text before $$x^2+y^2=z^2$$ and after.", True),
    ],
)
def test_math_is_typeset_as_embedded_svg(tmp_path, source, display):
    rendered = _markdown(tmp_path).render(source)
    assert '<img class="math-formula"' in rendered
    assert ('class="math-block"' in rendered) == display
    for path in (tmp_path / "math").glob("*.svg"):
        with pymupdf.open(path) as svg:
            assert svg[0].rect.width > 0
            assert svg[0].rect.height > 0
        assert "<path" in path.read_text(encoding="utf-8")


def test_math_preserves_code_and_escaped_dollars(tmp_path):
    rendered = _markdown(tmp_path).render(
        "Literal \\$5, inline `$x$`, and code:\n\n```latex\n$$x^2$$\n```"
    )
    assert "math-formula" not in rendered
    assert "$5" in rendered
    assert "<code>$x$</code>" in rendered
    assert "$$x^2$$" in rendered


def test_math_reuses_assets_and_limits_width(tmp_path):
    rendered = _markdown(tmp_path, width=40).render(
        r"$\frac{a+b+c+d+e+f+g}{1+x^2}$ and $\frac{a+b+c+d+e+f+g}{1+x^2}$"
    )
    assert len(list((tmp_path / "math").glob("*.svg"))) == 1
    widths = re.findall(r"style=\"width:([\d.]+)pt", rendered)
    assert len(widths) == 2
    assert all(float(width) <= 40 for width in widths)


@pytest.mark.asyncio
async def test_pdf_math_does_not_print_latex_source():
    pdf = await LessonPdfRenderer(Mock()).render(
        "Fourier transform",
        r"""# Continuous Fourier Transform

Forward transform:

$$ X(f)=\int_{-\infty}^{\infty}x(t)e^{-j2\pi ft}\,dt $$

Inverse transform:

$$ x(t)=\int_{-\infty}^{\infty}X(f)e^{j2\pi ft}\,df $$

Euler: $e^{-j\theta}=\cos(\theta)-j\sin(\theta)$ for signal $x(t)$.

```latex
$literal_code$
```
""",
    )
    with pymupdf.open(stream=pdf, filetype="pdf") as document:
        body = "\n".join(page.get_text() for page in list(document)[2:])
        assert "Forward transform" in body and "Inverse transform" in body
        assert "\\int" not in body
        assert "\\theta" not in body
        assert "$$" not in body
        assert "$literal_code$" in body
        assert sum(len(page.get_image_info()) for page in list(document)[2:]) >= 4
        assert len(document[1].get_links()) == 1
