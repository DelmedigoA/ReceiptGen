"""Small print-only graphics used by the fast-food receipt layout."""

from __future__ import annotations

from PIL import Image, ImageDraw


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
