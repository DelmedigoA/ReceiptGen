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
    if "\n" in text:
        lines = text.splitlines()
        return sum(text_height(font, line) for line in lines)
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
        horizontal_scale: float = 1.0,
    ) -> None:
        """Create a white canvas and prepare its drawing context."""
        if direction == "rtl" and not features.check("raqm"):
            raise RuntimeError(_RAQM_HINT)

        self.width = width
        self.font_path = Path(font_path)
        self.direction = direction
        self.background = background
        self.ink = ink
        self._horizontal_scale = horizontal_scale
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
        max_width: int | None = None,
    ) -> int:
        """Reduce ``preferred`` until ``text`` fits the available width."""
        limit = self.width if max_width is None else max_width
        size = max(minimum, preferred)
        while (
            size > minimum
            and max((self._font(size).getlength(line) for line in text.splitlines()), default=0.0)
            * self._horizontal_scale
            > limit
        ):
            size -= 1
        return size

    def text(
        self,
        text: str,
        *,
        x_factor: float,
        font_size: int,
        fill: int | None = None,
        x_offset: int = 0,
        bold: bool = False,
        direction: str | None = None,
    ) -> None:
        """Draw one line at the cursor and record its measured height.

        ``x_factor`` positions the line horizontally: the available gap from
        the right edge is divided by this value, so ``1`` is flush right, ``2``
        is centred, and larger values move further left. This preserves the
        original layout's positioning scheme.
        """
        font = self._font(font_size)
        width = max((font.getlength(line) for line in text.splitlines()), default=0.0)
        gap = self.width - width * self._horizontal_scale
        x = int(gap / x_factor) + x_offset
        self.text_at(text, x=x, font_size=font_size, fill=fill, bold=bold, direction=direction)

    def text_at(
        self,
        text: str,
        *,
        x: int,
        font_size: int,
        fill: int | None = None,
        direction: str | None = None,
        bold: bool = False,
    ) -> None:
        """Draw one line at an explicit horizontal position.

        Unlike :meth:`text`, this method does not derive the x position from
        the text width. It is intended for multi-column rows where one side is
        left-aligned and the other is right-aligned on the same line.

        ``direction`` overrides the canvas direction for one line. Use it for
        an LTR timestamp on an otherwise RTL receipt.
        """
        if "\n" in text:
            lines = text.splitlines()
            for index, line in enumerate(lines):
                self.text_at(
                    line,
                    x=x,
                    font_size=font_size,
                    fill=fill,
                    direction=direction,
                )
                if index < len(lines) - 1:
                    self.advance()
            return
        font = self._font(font_size)
        text_direction = direction or self.direction
        stroke_width = 1 if bold else 0
        line_height = text_height(font, text)
        self._ensure_height(self.y + line_height + 1)

        if self._horizontal_scale != 1.0:
            left, top, right, bottom = font.getbbox(
                text, direction=text_direction, stroke_width=stroke_width
            )
            if right > left and bottom > top:
                mask = Image.new("L", (right - left, bottom - top))
                ImageDraw.Draw(mask).text(
                    (-left, -top),
                    text,
                    fill=255,
                    font=font,
                    direction=text_direction,
                    stroke_width=stroke_width,
                )
                mask = mask.resize(
                    (max(1, round(mask.width * self._horizontal_scale)), mask.height),
                    Image.Resampling.LANCZOS,
                )
                position = (x + round(left * self._horizontal_scale), self.y + top)
                self._image.paste(self.ink if fill is None else fill, position, mask)
            self._line_height = max(1, bottom - top)
            return

        self._draw.text(
            xy=(x, self.y),
            text=text,
            fill=self.ink if fill is None else fill,
            font=font,
            direction=text_direction,
            stroke_width=stroke_width,
        )
        self._line_height = line_height

    def rule(self, *, font_size: int, char: str = "-", pad: int = 0) -> None:
        """Draw a dashed rule across the content width, optionally inset."""
        font = self._font(font_size)
        char_width = max(1.0, font.getlength(char) * self._horizontal_scale)
        available = max(1, self.width - 2 * pad)
        count = max(1, int(available / char_width))
        self.text_at(char * count, x=pad, font_size=font_size)

    def text_right(
        self,
        text: str,
        *,
        font_size: int,
        pad: int = 0,
        fill: int | None = None,
        bold: bool = False,
        direction: str | None = None,
    ) -> None:
        """Draw one line flush right, leaving ``pad`` pixels of margin."""
        font = self._font(font_size)
        x = max(0, int(self.width - font.getlength(text) * self._horizontal_scale - pad))
        self.text_at(text, x=x, font_size=font_size, fill=fill, bold=bold, direction=direction)

    def center_mask(self, mask: Image.Image) -> None:
        """Stamp a centered grayscale ink mask at the current row."""
        self._ensure_height(self.y + mask.height + 1)
        self._image.paste(self.ink, ((self.width - mask.width) // 2, self.y), mask)
        self._line_height = mask.height

    def horizontal_rule(self, *, pad: int, right_pad: int) -> None:
        """Draw a continuous one-pixel rule between the given insets."""
        self._ensure_height(self.y + 1)
        self._draw.line((pad, self.y, self.width - right_pad, self.y), fill=self.ink)
        self._line_height = 1

    def dashed_rule(self, *, pad: int, dash: int = 8, gap: int = 6) -> None:
        """Draw a one-pixel dashed rule between equal left and right insets."""
        self._ensure_height(self.y + 1)
        right = self.width - pad
        x = pad
        while x < right:
            end = min(x + dash, right)
            self._draw.line((x, self.y, end, self.y), fill=self.ink)
            x = end + gap
        self._line_height = 1

    def double_rule(self, *, pad: int, gap: int = 3) -> None:
        """Draw a pair of one-pixel rules separated by ``gap`` rows."""
        self._ensure_height(self.y + gap + 1)
        self._draw.line((pad, self.y, self.width - pad, self.y), fill=self.ink)
        self._draw.line((pad, self.y + gap, self.width - pad, self.y + gap), fill=self.ink)
        self._line_height = gap + 1

    def advance(self, space: int = 0) -> None:
        """Move the cursor below the previous line, plus ``space`` pixels."""
        self.y += self._line_height + space

    def barcode(
        self, number: str, *, width: int, font_path: Path, bars_height: int | None = None
    ) -> int:
        """Paste a Code39 barcode at the cursor and return its height."""
        barcode_width = min(width, self.width)
        image = render_code39(
            number, width=barcode_width, font_path=font_path, bars_height=bars_height
        )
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
        self.y = self._image.height

    def pad_top(self, height: int) -> None:
        """Prepend ``height`` blank rows above the content."""
        if height <= 0:
            return

        pixels = np.asarray(self._image)
        padding = np.full((height, pixels.shape[1]), WHITE, dtype=pixels.dtype)
        self._image = Image.fromarray(np.vstack((padding, pixels)), "L")
        self._draw = ImageDraw.Draw(self._image)
        self.y += height

    def pad_bottom(self, height: int) -> None:
        """Append ``height`` blank rows below the content."""
        if height <= 0:
            return

        pixels = np.asarray(self._image)
        padding = np.full((height, pixels.shape[1]), WHITE, dtype=pixels.dtype)
        self._image = Image.fromarray(np.vstack((pixels, padding)), "L")
        self._draw = ImageDraw.Draw(self._image)
        self.y = self._image.height
