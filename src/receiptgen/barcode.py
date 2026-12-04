"""Barcode rendering for receipt footers."""

from __future__ import annotations

import io
from pathlib import Path
from typing import TypedDict

import barcode
from barcode.writer import ImageWriter
from PIL import Image, ImageOps


class _BarcodeOptions(TypedDict, total=False):
    """Options accepted by :class:`barcode.writer.ImageWriter`."""

    background: tuple[int, int, int]
    foreground: tuple[int, int, int]
    text_distance: int
    center_text: bool
    quiet_zone: float
    font_size: int
    module_width: float
    module_height: float
    font_path: str


#: Options retained from the original receipt layout.
_BARCODE_OPTIONS: _BarcodeOptions = {
    "background": (255, 255, 255),
    "foreground": (0, 0, 0),
    "text_distance": 8,
    "center_text": True,
    "quiet_zone": 1.0,
    "font_size": 16,
    "module_width": 0.25,
    "module_height": 20.0,
}


def render_code39(
    number: str, *, width: int, font_path: Path, bars_height: int | None = None
) -> Image.Image:
    """Render a Code39 barcode as a grayscale image at ``width`` pixels.

    Args:
        number: Value encoded in the barcode.
        width: Final rendered width in pixels. Height keeps the aspect ratio.
        font_path: Font for the digits printed beneath the bars.
        bars_height: Draw only the supplied value as bars at this pixel height.

    Returns:
        A grayscale image with a white background.
    """
    options = {**_BARCODE_OPTIONS, "font_path": str(font_path)}
    if bars_height is not None:
        options["font_size"] = 0
    buffer = io.BytesIO()
    code39 = barcode.get_barcode_class("code39")
    code39(number, writer=ImageWriter(), add_checksum=bars_height is None).write(
        buffer, options=options
    )
    buffer.seek(0)

    with Image.open(buffer) as rendered:
        code = rendered.convert("L")

    if bars_height is not None:
        bounds = ImageOps.invert(code).getbbox()
        if bounds:
            code = code.crop((0, bounds[1], code.width, bounds[3]))
        return code.resize((width, bars_height))
    height = max(1, int(code.height * (width / code.width)))
    return code.resize((width, height))


def code128_mask(number: str, *, width: int, height: int) -> Image.Image:
    """Draw a Code128 ink mask with whole-pixel modules when space allows."""
    code128 = barcode.get_barcode_class("code128")
    modules = "0" * 10 + code128(number).build()[0] + "0" * 10
    pixels = bytes(255 if bit == "1" else 0 for bit in modules)
    strip = Image.frombytes("L", (len(modules), 1), pixels)
    module_width = max(1, width // len(modules))
    return strip.resize((min(width, len(modules) * module_width), height), Image.Resampling.NEAREST)
