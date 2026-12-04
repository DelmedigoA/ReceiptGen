"""Build the source comparison and matched crops for the paid check example."""

from __future__ import annotations

from itertools import pairwise
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
INPUTS = ROOT / "assets/imitations/restaurant-check"
OUTPUT = INPUTS / "comparison.png"
FONT_PATH = ROOT / "src/receiptgen/resources/hebrew/fast_food/fonts/Assistant[wght].ttf"
PAPER_WIDTH = 560

_LEFT_EDGE = ((145, 5), (138, 200), (132, 400), (125, 600), (118, 800), (112, 999))
_RIGHT_EDGE = ((535, 24), (545, 400), (560, 600), (582, 800), (610, 988))


def _font(size: int, weight: int = 400) -> ImageFont.FreeTypeFont:
    """Load the bundled Assistant face at one of the reviewed weights."""
    face = ImageFont.truetype(str(FONT_PATH), size=size)
    if face.get_variation_axes():
        face.set_variation_by_axes([weight])
    return face


def _edge_x(y: float, points: tuple[tuple[int, int], ...]) -> float:
    """Interpolate one paper edge at vertical coordinate ``y``."""
    for (x0, y0), (x1, y1) in pairwise(points):
        if y0 <= y <= y1:
            fraction = (y - y0) / (y1 - y0)
            return x0 + (x1 - x0) * fraction
    return float(points[0][0] if y < points[0][1] else points[-1][0])


def _reference_paper() -> Image.Image:
    """Return the source receipt cutout without its tabletop scene."""
    image = Image.open(INPUTS / "original.jpg").convert("RGBA")
    perimeter = [*_RIGHT_EDGE, *_LEFT_EDGE[::-1]]
    mask = Image.new("L", image.size, 0)
    ImageDraw.Draw(mask).polygon(perimeter, fill=255)
    image.putalpha(mask)
    return image.crop((112, 5, 611, 1000))


def build() -> Image.Image:
    """Create the full comparison and three paper-width-matched detail pairs."""
    candidate = Image.open(INPUTS / "english.png").convert("RGBA")
    reference = _reference_paper()
    width_x = _edge_x(500, _RIGHT_EDGE) - _edge_x(500, _LEFT_EDGE)
    reference_scale = PAPER_WIDTH / width_x
    full_reference = reference.resize(
        (round(reference.width * reference_scale), round(reference.height * reference_scale)),
        Image.Resampling.LANCZOS,
    )
    full_candidate = candidate.resize(
        (PAPER_WIDTH, round(candidate.height * PAPER_WIDTH / candidate.width)),
        Image.Resampling.LANCZOS,
    )
    full_height = max(full_reference.height, full_candidate.height) + 110
    board = Image.new("RGBA", (1300, full_height + 1100), (239, 238, 234, 255))
    draw = ImageDraw.Draw(board)
    draw.text((35, 16), "REFERENCE · HF train row 104", font=_font(24, 700), fill=(36, 36, 35))
    draw.text(
        (680, 16), "IMPLEMENTATION · CINDER FIG KITCHEN", font=_font(24, 700), fill=(36, 36, 35)
    )
    draw.text((35, 50), "Original restaurant check, paper crop", font=_font(17), fill=(80, 80, 80))
    draw.text(
        (680, 50), "Seed 104 · 6 items · flat white · no noise", font=_font(17), fill=(80, 80, 80)
    )
    board.alpha_composite(full_reference, (35, 88))
    board.alpha_composite(full_candidate, (680, 88))

    cursor = full_height + 10
    sections = (
        ("ITEM ROWS", 415, 640, 395, 710),
        ("TOTALS + AUTHORIZATION", 641, 822, 720, 940),
        ("TIP + SIGNATURE", 823, 998, 940, 1241),
    )
    for title, source_top, source_bottom, candidate_top, candidate_bottom in sections:
        middle = (source_top + source_bottom) / 2
        left = _edge_x(middle, _LEFT_EDGE)
        right = _edge_x(middle, _RIGHT_EDGE)
        source_crop = reference.crop(
            (round(left - 112), source_top - 5, round(right - 112), source_bottom - 5)
        )
        source_scale = PAPER_WIDTH / (right - left)
        source_crop = source_crop.resize(
            (PAPER_WIDTH, round(source_crop.height * source_scale)), Image.Resampling.LANCZOS
        )
        candidate_crop = candidate.crop((0, candidate_top, 660, candidate_bottom)).resize(
            (PAPER_WIDTH, round((candidate_bottom - candidate_top) * PAPER_WIDTH / 660)),
            Image.Resampling.LANCZOS,
        )
        draw = ImageDraw.Draw(board)
        draw.text((35, cursor), title, font=_font(20, 700), fill=(36, 36, 35))
        draw.text((680, cursor), title, font=_font(20, 700), fill=(36, 36, 35))
        board.alpha_composite(source_crop, (35, cursor + 30))
        board.alpha_composite(candidate_crop, (680, cursor + 30))
        cursor += max(source_crop.height, candidate_crop.height) + 44

    return board.crop((0, 0, 1300, cursor + 12))


if __name__ == "__main__":
    build().convert("RGB").save(OUTPUT, optimize=True)
