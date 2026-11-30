"""A grayscale canvas with a flowing cursor for receipt layout.

Pillow draws pixels; receipts need text lines that advance downward, optional
right-to-left shaping, and a growing canvas so a long receipt is never clipped.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, features

from .barcode import render_code39

WHITE = 255
BLACK = 0

_RAQM_HINT = (
    "RTL text requires Pillow built with Raqm. On macOS, use Python 3.15 "
    "(uv run --python 3.15) or install libraqm and rebuild Pillow."
)


def text_height(font: ImageFont.FreeTypeFont, text: str) -> int:
    """Return the vertical space one line of ``text`` occupies.

    This reproduces the original measurement, including the font's ink offset,
    because layout coordinates depend on it.
    """
    ascent, descent = font.getmetrics()
    (_, _), (_, offset_y) = font.font.getsize(text)
    return ascent - offset_y + descent


class Canvas:
    """Grayscale drawing surface with a vertical cursor.

    Attributes:
        width: Canvas width in pixels.
        font_path: TrueType font used for all text.
        direction: Pillow text direction, normally ``rtl``.
        background: Background pixel value.
        ink: Default text pixel value.
        y: Top edge of the next line.
    """

    width: int
    font_path: Path
    direction: str
    background: int
    ink: int
    y: int
    _image: Image.Image
    _draw: ImageDraw.ImageDraw
    _fonts: dict[int, ImageFont.FreeTypeFont]
    _line_height: int

    def __init__(
        self,
        *,
        width: int,
        height: int,
        font_path: Path,
        direction: str = "rtl",
        background: int = WHITE,
        ink: int = BLACK,
    ) -> None:
        """Create a white canvas and prepare its drawing context."""
        if direction == "rtl" and not features.check("raqm"):
            raise RuntimeError(_RAQM_HINT)

        self.width = width
        self.font_path = Path(font_path)
        self.direction = direction
        self.background = background
        self.ink = ink
        self.y = 0

        self._image = Image.new("L", (width, height), background)
        self._draw = ImageDraw.Draw(self._image)
        self._fonts: dict[int, ImageFont.FreeTypeFont] = {}
        self._line_height = 0

    @property
    def image(self) -> Image.Image:
        """The rendered image, mutated in place as content is drawn."""
        return self._image

    def _font(self, size: int) -> ImageFont.FreeTypeFont:
        """Return a cached font at ``size`` pixels."""
        if size not in self._fonts:
            self._fonts[size] = ImageFont.truetype(str(self.font_path), size=size)
        return self._fonts[size]

    def _ensure_height(self, required: int) -> None:
        """Grow the canvas if ``required`` pixels do not fit."""
        if required <= self._image.height:
            return
        new_height = max(required + 200, self._image.height * 2)
        grown = Image.new("L", (self.width, new_height), self.background)
        grown.paste(self._image, (0, 0))
        self._image = grown
        self._draw = ImageDraw.Draw(self._image)

    def fit_font_size(
        self,
        text: str,
        preferred: int,
        *,
        minimum: int = 6,
    ) -> int:
        """Reduce ``preferred`` until ``text`` fits the canvas width."""
        size = max(minimum, preferred)
        while size > minimum and self._font(size).getlength(text) > self.width:
            size -= 1
        return size

    def text(
        self,
        text: str,
        *,
        x_factor: float,
        font_size: int,
        fill: int | None = None,
    ) -> None:
        """Draw one line at the cursor and record its measured height.

        ``x_factor`` positions the line horizontally: the available gap from
        the right edge is divided by this value, so ``1`` is flush right, ``2``
        is centred, and larger values move further left. This preserves the
        original layout's positioning scheme.
        """
        font = self._font(font_size)
        gap = self.width - font.getlength(text)
        x = int(gap / x_factor)
        line_height = text_height(font, text)
        self._ensure_height(self.y + line_height + 1)

        self._draw.text(
            xy=(x, self.y),
            text=text,
            fill=self.ink if fill is None else fill,
            font=font,
            direction=self.direction,
        )
        self._line_height = line_height

    def advance(self, space: int = 0) -> None:
        """Move the cursor below the previous line, plus ``space`` pixels."""
        self.y += self._line_height + space

    def barcode(self, number: str, *, width: int, font_path: Path) -> int:
        """Paste a Code39 barcode at the cursor and return its height."""
        barcode_width = min(width, self.width)
        image = render_code39(number, width=barcode_width, font_path=font_path)
        self._ensure_height(self.y + image.height + 1)

        x = (self.width - barcode_width) // 2
        self._image.paste(image, (x, self.y))
        self._line_height = image.height
        return image.height

    def crop_white_borders(self) -> None:
        """Trim empty rows above and below the drawn content."""
        pixels = np.asarray(self._image)
        non_white = np.flatnonzero(~np.all(pixels == WHITE, axis=1))
        if non_white.size == 0:
            return

        top = int(non_white[0])
        bottom = int(non_white[-1]) + 1
        cropped = pixels[top:bottom, :]
        self._image = Image.fromarray(cropped, "L")
        self._draw = ImageDraw.Draw(self._image)
