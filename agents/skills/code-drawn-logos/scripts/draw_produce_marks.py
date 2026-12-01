"""Draw three small produce marks using Pillow geometry."""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

_SCALE = 4
_INK = (38, 38, 38)


def _scaled_box(box: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    """Scale an integer-coordinate bounding box for supersampling."""
    return tuple(value * _SCALE for value in box)


def _scaled_points(points: tuple[tuple[int, int], ...]) -> list[tuple[int, int]]:
    """Scale polygon points for supersampling."""
    return [(x * _SCALE, y * _SCALE) for x, y in points]


def _draw_citrus(draw: ImageDraw.ImageDraw) -> None:
    """Draw a round citrus cross-section and one leaf."""
    draw.ellipse(_scaled_box((37, 39, 213, 215)), fill=_INK)
    draw.ellipse(_scaled_box((55, 57, 195, 197)), fill="white")
    draw.ellipse(_scaled_box((68, 70, 182, 184)), fill=_INK)
    center = (125, 127)
    for end in ((125, 74), (170, 103), (171, 151), (141, 178), (96, 176), (78, 136), (94, 96)):
        draw.line(_scaled_points((center, end)), fill="white", width=6 * _SCALE)
    draw.polygon(
        _scaled_points(((119, 48), (126, 26), (149, 12), (174, 16), (159, 35), (133, 49))),
        fill=_INK,
    )
    draw.line(_scaled_points(((126, 43), (158, 21))), fill="white", width=4 * _SCALE)


def _draw_carrots(draw: ImageDraw.ImageDraw) -> None:
    """Draw a tied bunch of three carrots with broad, simple leaves."""
    leaves = (
        ((75, 92), (53, 56), (63, 23), (84, 58)),
        ((89, 83), (88, 42), (107, 13), (112, 59)),
        ((108, 84), (128, 45), (158, 29), (137, 68)),
        ((157, 91), (162, 48), (184, 19), (184, 65)),
        ((174, 99), (198, 62), (222, 52), (204, 91)),
    )
    for shape in leaves:
        draw.polygon(_scaled_points(shape), fill=_INK)

    carrots = (
        ((74, 87), (121, 99), (103, 201), (91, 225), (87, 196)),
        ((105, 82), (151, 90), (141, 197), (128, 225), (126, 194)),
        ((146, 83), (190, 91), (163, 194), (145, 218), (150, 190)),
    )
    for shape in carrots:
        draw.polygon(_scaled_points(shape), fill=_INK)

    for x, y in ((91, 123), (91, 150), (132, 119), (132, 148), (165, 121), (158, 148)):
        draw.line(_scaled_points(((x - 8, y - 3), (x + 7, y + 1))), fill="white", width=5 * _SCALE)
    draw.polygon(_scaled_points(((85, 89), (155, 97), (152, 113), (82, 105))), fill=_INK)
    draw.line(_scaled_points(((99, 102), (94, 115))), fill="white", width=4 * _SCALE)
    draw.line(_scaled_points(((142, 107), (148, 119))), fill="white", width=4 * _SCALE)


def _draw_broccoli(draw: ImageDraw.ImageDraw) -> None:
    """Draw a compact broccoli crown over a single stem."""
    draw.polygon(_scaled_points(((111, 139), (150, 139), (166, 220), (96, 220))), fill=_INK)
    for box in (
        (45, 82, 124, 161),
        (82, 43, 154, 133),
        (126, 58, 208, 151),
        (160, 91, 221, 158),
        (66, 103, 177, 181),
    ):
        draw.ellipse(_scaled_box(box), fill=_INK)
    draw.line(_scaled_points(((129, 148), (130, 195))), fill="white", width=7 * _SCALE)
    draw.line(_scaled_points(((124, 161), (96, 145))), fill="white", width=6 * _SCALE)
    draw.line(_scaled_points(((137, 165), (161, 145))), fill="white", width=6 * _SCALE)


def draw_sheet() -> Image.Image:
    """Return a labeled sheet of antialiased produce mark concepts."""
    sheet = Image.new("RGB", (1080 * _SCALE, 440 * _SCALE), "white")
    marks = (
        ("CITRUS", _draw_citrus),
        ("CARROTS", _draw_carrots),
        ("BROCCOLI", _draw_broccoli),
    )
    font = ImageFont.load_default(size=22 * _SCALE)

    for center_x, (label, draw_mark) in zip((180, 540, 900), marks, strict=True):
        mark = Image.new("RGB", (250 * _SCALE, 250 * _SCALE), "white")
        draw_mark(ImageDraw.Draw(mark))
        sheet.paste(mark, ((center_x - 125) * _SCALE, 36 * _SCALE))

        label_draw = ImageDraw.Draw(sheet)
        label_box = label_draw.textbbox((0, 0), label, font=font)
        label_width = label_box[2] - label_box[0]
        label_draw.text(
            (center_x * _SCALE - label_width // 2, 320 * _SCALE),
            label,
            fill=(96, 96, 96),
            font=font,
        )

    return sheet.resize((1080, 440), Image.Resampling.LANCZOS)


def main() -> None:
    """Draw the example sheet and save it to the requested path."""
    parser = argparse.ArgumentParser(description=__doc__)
    default_output = Path(__file__).resolve().parents[1] / "assets" / "produce-mark-examples.png"
    parser.add_argument("--output", type=Path, default=default_output)
    args = parser.parse_args()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    draw_sheet().save(args.output)
    print(args.output)


if __name__ == "__main__":
    main()
