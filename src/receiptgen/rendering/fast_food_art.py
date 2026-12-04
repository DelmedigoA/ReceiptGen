"""Small print-only graphics used by the fast-food receipt layout."""

from __future__ import annotations

import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

_EDGE_INK = (236, 176, 35)


def decorate_fast_food_print(
    image: Image.Image,
    *,
    font_path: Path,
    seed: int,
    back_print: bool = True,
    edge_print: bool = True,
) -> Image.Image:
    """Add reversed show-through and the printed vertical edge legend."""
    paper = image.convert("RGB")
    width, height = paper.size

    if back_print:
        mask = Image.new("L", paper.size)
        draw = ImageDraw.Draw(mask)
        title_font = ImageFont.truetype(str(font_path), max(7, round(width * 0.061)))
        body_font = ImageFont.truetype(str(font_path), max(6, round(width * 0.028)))
        blocks = (
            (0.07, "ORDER AHEAD"),
            (0.21, "FRESH OFF THE GRILL"),
            (0.30, "MADE TO ORDER"),
            (0.42, "QUICK PICKUP"),
            (0.54, "CHECK THE MENU"),
            (0.67, "MADE TO ORDER"),
            (0.79, "FRESH OFF THE GRILL"),
            (0.89, "ORDER AHEAD"),
        )
        rng = random.Random(f"{seed}:fast-food-back-print")
        for top, heading in blocks:
            x = round(width * rng.uniform(0.09, 0.23))
            y = round(height * top + width * rng.uniform(-0.04, 0.04))
            density = rng.randint(24, 36) + (17 if top in (0.30, 0.42) else 0)
            draw.text((x, y), heading, font=title_font, fill=density)
            draw.text(
                (x, y + round(width * 0.083)),
                "ORDER AHEAD FOR PICKUP",
                font=body_font,
                fill=rng.randint(15, 25),
            )
            draw.text(
                (x, y + round(width * 0.13)),
                "CHECK THE MENU IN STORE",
                font=body_font,
                fill=rng.randint(10, 20),
            )
        mask = ImageOps.mirror(mask).filter(ImageFilter.GaussianBlur(max(0.6, width / 220)))
        paper.paste((47, 55, 59), (0, 0, width, height), mask)

    if edge_print:
        font_size = max(7, round(width * 0.034))
        font = ImageFont.truetype(str(font_path), font_size)
        label = Image.new(
            "RGBA",
            (round(font.getlength("PLEASE TURN OVER")) + 2 * font_size, round(font_size * 1.3)),
        )
        draw = ImageDraw.Draw(label)
        draw.text(
            (font_size * 1.4, label.height // 2),
            "PLEASE TURN OVER",
            font=font,
            anchor="lm",
            fill=_EDGE_INK,
            stroke_width=1,
            stroke_fill=_EDGE_INK,
        )
        draw.polygon(
            ((1, 2), (font_size - 1, label.height // 2), (1, label.height - 3)),
            fill=_EDGE_INK,
        )
        vertical = label.transpose(Image.Transpose.ROTATE_270)
        x = width - vertical.width - max(2, width // 55)
        for top in range(-vertical.height // 3, height, vertical.height):
            paper.paste(vertical, (x, top), vertical)

    return paper


def pickup_number_mask(number: str, height: int) -> Image.Image:
    """Build a bold, condensed pickup number from a simple digit grid."""
    strokes = (
        ((2, 2), (8, 2), (10, 5), (10, 23), (8, 26), (2, 26), (0, 23), (0, 5), (2, 2)),
        ((1, 5), (4, 5), (7, 2), (7, 26)),
        ((1, 7), (1, 5), (3, 2), (8, 2), (10, 5), (10, 10), (1, 22), (1, 26), (10, 26)),
        (
            (1, 3),
            (3, 2),
            (8, 2),
            (10, 5),
            (10, 10),
            (7, 13),
            (10, 16),
            (10, 23),
            (8, 26),
            (3, 26),
            (1, 24),
        ),
        ((8, 2), (1, 17), (11, 17), (8, 2), (8, 26)),
        ((10, 2), (2, 2), (1, 12), (7, 12), (10, 15), (10, 23), (8, 26), (3, 26), (1, 24)),
        (
            (9, 2),
            (5, 2),
            (2, 6),
            (1, 10),
            (1, 23),
            (3, 26),
            (8, 26),
            (10, 23),
            (10, 16),
            (7, 13),
            (3, 13),
            (1, 16),
        ),
        ((1, 2), (10, 2), (10, 5), (5, 15), (4, 20), (4, 26)),
        (
            (5, 13),
            (2, 12),
            (1, 9),
            (1, 5),
            (3, 2),
            (8, 2),
            (10, 5),
            (10, 9),
            (8, 12),
            (5, 13),
            (2, 15),
            (1, 18),
            (1, 23),
            (3, 26),
            (8, 26),
            (10, 23),
            (10, 18),
            (8, 15),
            (5, 13),
        ),
        (
            (10, 12),
            (8, 15),
            (3, 15),
            (1, 12),
            (1, 5),
            (3, 2),
            (8, 2),
            (10, 5),
            (10, 23),
            (8, 26),
            (3, 26),
            (1, 24),
        ),
    )
    grid = Image.new("L", (12 * len(number), 28))
    draw = ImageDraw.Draw(grid)
    for index, digit in enumerate(number):
        draw.line([(12 * index + x, y) for x, y in strokes[int(digit)]], fill=255, width=2)
    width = max(1, round(height * grid.width / grid.height * 0.88))
    return grid.resize((width, height), Image.Resampling.BILINEAR)
