from unittest.mock import Mock

import pymupdf
import pytest

from modules.learning.infrastructure.pdf.lesson_pdf_renderer import LessonPdfRenderer
from modules.learning.infrastructure.pdf.markdown_to_typst import convert_latex_to_typst


@pytest.mark.parametrize(
    "source,display",
    [
        (r"x(t)", False),
        (r"X(f)=\int_{-\infty}^{\infty}x(t)e^{-j2\pi ft}\,dt", True),
        (r"\frac{1}{N}\sum_{n=0}^{N-1} x[n]", True),
        (r"x^2+y^2=z^2", True),
    ],
)
def test_latex_converts_to_native_typst_math(source, display):
    rendered = convert_latex_to_typst(source, display=display)
    if display:
        assert rendered.startswith("\n$ ")
        assert rendered.endswith(" $\n")
    else:
        assert rendered.startswith("$")
        assert rendered.endswith("$")
        assert not rendered.startswith("$ ")
    assert "\\int" not in rendered
    assert "\\frac" not in rendered


@pytest.mark.asyncio
async def test_pdf_math_renders_natively_and_preserves_code_and_escaped_dollars():
    pdf = await LessonPdfRenderer(Mock()).render(
        "Fourier transform",
        r"""# Continuous Fourier Transform

Literal \$5 and inline `$x$`.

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
        assert len(document) >= 3
        body = "\n".join(page.get_text() for page in list(document)[2:])
        assert "Forward transform" in body and "Inverse transform" in body
        assert "$5" in body
        assert "$x$" in body
        assert "$literal_code$" in body
        assert "\\int" not in body
        assert "\\theta" not in body
        assert "$$" not in body
        # Table of contents on page 2 should have clickable internal link(s).
        assert len(document[1].get_links()) >= 1


@pytest.mark.asyncio
async def test_pdf_math_handles_typst_015_modifiers_and_unknown_macros():
    pdf = await LessonPdfRenderer(Mock()).render(
        "Đạo hàm",
        r"""# Đạo hàm

Toán tử: $A \otimes B$, $u \odot v$, $x \ominus y$, $\bm{w}$, và $\left.\frac{dy}{dx}\Big|_{x=0}\right.$.

Macro lạ không crash PDF: $\unknownCustomMacro{x}$.
""",
    )
    with pymupdf.open(stream=pdf, filetype="pdf") as document:
        assert len(document) >= 3
        body = document[2].get_text()
        assert "Toán tử:" in body
        assert "Macro lạ không crash PDF:" in body


@pytest.mark.asyncio
async def test_pdf_math_renders_extensible_arrows():
    pdf = await LessonPdfRenderer(Mock()).render(
        "Hàm số",
        r"""# Mục tiêu

$$
x \xrightarrow{f_w} \hat y \xrightarrow{L} \text{sai số} \xrightarrow{\nabla_w L} \text{cập nhật tham số}
$$

Và mũi tên hai chiều: $A \xleftarrow[g]{f} B$.
""",
    )
    with pymupdf.open(stream=pdf, filetype="pdf") as document:
        assert len(document) >= 3
        body = document[2].get_text()
        assert "\\xrightarrow" not in body
        assert "\\xleftarrow" not in body
        assert "\\text" not in body
        assert "sai số" in body
        assert "cập nhật tham số" in body
