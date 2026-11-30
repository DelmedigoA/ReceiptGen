"""A tiny drawing canvas tailored to receipt layout.

Pillow gives you pixels but no layout. This class adds the three things receipt
rendering needs: a vertical cursor that flows downward, right-to-left text
anchored to the page margins, and a canvas that grows instead of clipping when
content runs longer than expected.

Text is drawn with Raqm (Pillow's bundled shaper) using ``direction="rtl"`` and
``language="he"``, which is what produces correct Hebrew shaping and
bidirectional ordering of numbers inside Hebrew lines.
"""

from __future__ import annotations

import io
from pathlib import Path

import barcode
from barcode.writer import ImageWriter
from PIL import Image, ImageDraw, ImageFont, features

#: Background/ink values for Pillow's ``L`` (8-bit grayscale) mode.
WHITE = 255
BLACK = 0

_RAQM_HINT = (
    "RTL text requires Pillow built with Raqm. On macOS, use Python 3.15 "
    "(uv run --python 3.15) or install libraqm and rebuild Pillow."
)


class Canvas:
    """Grayscale canvas with a flowing cursor and receipt-oriented helpers."""

    def __init__(
        self,
        *,
        width: int,
        font_path: Path,
        height: int = 1200,
        margin_x: int = 24,
        margin_top: int = 20,
        margin_bottom: int = 26,
        line_spacing: float = 0.35,
        direction: str = "rtl",
        background: int = WHITE,
        ink: int = BLACK,
    ) -> None:
        self.width = width
        self.margin_x = margin_x
        self.margin_top = margin_top
        self.margin_bottom = margin_bottom
        self.line_spacing = line_spacing
        self.direction = direction
        self.language = "he" if direction == "rtl" else "en"
        self.background = background
        self.ink = ink

        if direction == "rtl" and not features.check("raqm"):
            raise RuntimeError(_RAQM_HINT)

        self.font_path = Path(font_path)
        self._fonts: dict[int, ImageFont.FreeTypeFont] = {}
        self._image = Image.new("L", (width, height), background)
        self._draw = ImageDraw.Draw(self._image)

        #: Vertical position of the next line's top edge.
        self.y = margin_top

    # ------------------------------------------------------------------ geometry

    @property
    def left(self) -> int:
        """X coordinate of the left content edge."""
        return self.margin_x

    @property
    def right(self) -> int:
        """X coordinate of the right content edge."""
        return self.width - self.margin_x

    @property
    def image(self) -> Image.Image:
        """The underlying image (mutated as you draw)."""
        return self._image

    def font(self, size: int) -> ImageFont.FreeTypeFont:
        """Return a cached font at ``size`` pixels."""
        if size not in self._fonts:
            self._fonts[size] = ImageFont.truetype(str(self.font_path), size=size)
        return self._fonts[size]

    def line_height(self, size: int) -> int:
        """Height of one line at ``size``, including ascender and descender."""
        ascent, descent = self.font(size).getmetrics()
        return ascent + descent

    def advance_for(self, size: int, spacing: float | None = None) -> int:
        """Distance the cursor moves after a line of ``size``."""
        gap = self.line_spacing if spacing is None else spacing
        return self.line_height(size) + round(size * gap)

    def _x_for_anchor(self, anchor: str) -> int:
        """Resolve the default x coordinate for a horizontal anchor."""
        horizontal = anchor[0]
        if horizontal == "r":
            return self.right
        if horizontal == "l":
            return self.left
        if horizontal == "m":
            return self.width // 2
        raise ValueError(f"unsupported horizontal anchor: {anchor!r}")

    def _ensure_space(self, required: int) -> None:
        """Grow the image if ``required`` pixels of height do not fit."""
        if required <= self._image.height:
            return
        new_height = max(required + 200, self._image.height * 2)
        grown = Image.new("L", (self.width, new_height), self.background)
        grown.paste(self._image, (0, 0))
        self._image = grown
        self._draw = ImageDraw.Draw(self._image)

    # ---------------------------------------------------------------------- text

    def text(
        self,
        text: str,
        *,
        size: int,
        x: int | None = None,
        y: int | None = None,
        anchor: str = "ra",
        fill: int | None = None,
        spacing: float | None = None,
    ) -> tuple[float, float, float, float]:
        """Draw one line and return its bounding box.

        Args:
            text: Already-final string. Bidi reordering of embedded numbers is
                handled by Raqm, so do not pre-reverse anything.
            size: Font size in pixels.
            x: Anchor point. Defaults to the right margin for ``ra``, the left
                margin for ``la``, and the page centre for ``ma``.
            y: Top of the line. Defaults to the current cursor, which then
                advances; pass ``y`` explicitly to draw several runs on one line
                and move the cursor yourself.
            anchor: Pillow anchor, e.g. ``ra`` (right/ascender) or ``la``.
            fill: Ink value; defaults to the canvas ink.
            spacing: Extra line spacing for this call only.
        """
        font = self.font(size)
        top = self.y if y is None else y
        left = self._x_for_anchor(anchor) if x is None else x
        self._ensure_space(top + self.line_height(size) + self.margin_bottom)

        box = self._draw.textbbox(
            (left, top),
            text,
            font=font,
            anchor=anchor,
            direction=self.direction,
            language=self.language,
        )
        self._draw.text(
            (left, top),
            text,
            font=font,
            fill=self.ink if fill is None else fill,
            anchor=anchor,
            direction=self.direction,
            language=self.language,
        )
        if y is None:
            self.y = top + self.advance_for(size, spacing)
        return box

    def newline(self, pixels: int) -> None:
        """Move the cursor down by a fixed number of pixels."""
        self.y += pixels

    # ------------------------------------------------------------------- shapes

    def rule(self, *, gap: int = 6, dashed: bool = False) -> None:
        """Draw a horizontal rule and leave equal space above and below it."""
        self._ensure_space(self.y + gap * 2 + self.margin_bottom)
        self.y += gap
        if dashed:
            step = 6
            for x in range(self.left, self.right, step):
                self._draw.line(
                    [(x, self.y), (min(x + step - 2, self.right), self.y)], fill=self.ink
                )
        else:
            self._draw.line([(self.left, self.y), (self.right, self.y)], fill=self.ink, width=1)
        self.y += gap

    # ------------------------------------------------------------------ barcode

    def barcode(self, number: str, *, width_ratio: float = 0.9, gap: int = 8) -> int:
        """Render a Code39 barcode for ``number``, centre it, and return its height."""
        options = {
            "module_width": 0.25,
            "module_height": 18.0,
            "font_size": 9,
            "text_distance": 2.5,
            "quiet_zone": 1.0,
            "center_text": True,
        }
        buffer = io.BytesIO()
        code39 = barcode.get_barcode_class("code39")
        code39(number, writer=ImageWriter(), add_checksum=False).write(buffer, options=options)
        buffer.seek(0)

        with Image.open(buffer) as rendered:
            code = rendered.convert("L")

        target_width = int((self.right - self.left) * width_ratio)
        target_height = round(code.height * target_width / code.width)
        code = code.resize((target_width, target_height), Image.Resampling.LANCZOS)

        self._ensure_space(self.y + target_height + self.margin_bottom)
        self._image.paste(code, ((self.width - target_width) // 2, self.y))
        self.y += target_height + gap
        return target_height

    # --------------------------------------------------------------------- crop

    def crop(self, *, min_height: int) -> Image.Image:
        """Trim the empty tail of the canvas, keeping ``min_height`` minimum."""
        bottom = min(self._image.height, max(min_height, self.y + self.margin_bottom))
        return self._image.crop((0, 0, self.width, bottom))
