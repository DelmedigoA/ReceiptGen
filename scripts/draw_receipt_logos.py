"""Draw and export the bundled grocery receipt marks with Pillow."""

from __future__ import annotations

import argparse
from collections.abc import Callable
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from receiptgen.data.resources import resources_root

_SCALE = 5
_SIZE = 128
_INK = (38, 38, 38)
_Point = tuple[int, int]
_Box = tuple[int, int, int, int]


class _Mark:
    """Compose a supersampled ink mask on a 100-unit square."""

    def __init__(self) -> None:
        self.mask = Image.new("L", (100 * _SCALE, 100 * _SCALE))
        self.draw = ImageDraw.Draw(self.mask)

    def oval(self, box: _Box, *, cut: bool = False) -> None:
        """Paint or cut an ellipse."""
        self.draw.ellipse(tuple(v * _SCALE for v in box), fill=0 if cut else 255)

    def box(self, box: _Box, radius: int, *, cut: bool = False) -> None:
        """Paint or cut a rounded rectangle."""
        self.draw.rounded_rectangle(
            tuple(v * _SCALE for v in box), radius=radius * _SCALE, fill=0 if cut else 255
        )

    def poly(self, *points: _Point, cut: bool = False) -> None:
        """Paint or cut a polygon."""
        self.draw.polygon([(x * _SCALE, y * _SCALE) for x, y in points], fill=0 if cut else 255)

    def image(self) -> Image.Image:
        """Return the antialiased mark with a transparent background."""
        result = Image.new("RGBA", (_SIZE, _SIZE), _INK)
        result.putalpha(self.mask.resize(result.size, Image.Resampling.LANCZOS))
        return result


def _apple_crate(mark: _Mark) -> None:
    """Draw an apple sitting in a low produce crate."""
    mark.oval((24, 29, 56, 66))
    mark.oval((44, 29, 76, 66))
    mark.poly((47, 35), (46, 21), (52, 20), (54, 34))
    mark.poly((50, 26), (54, 16), (71, 12), (67, 23), (59, 28))
    mark.box((13, 58, 87, 68), 3)
    mark.poly((17, 66), (83, 66), (77, 89), (23, 89))
    for x in (30, 46, 62):
        mark.box((x, 72, x + 8, 83), 3, cut=True)


def _citrus_wedge(mark: _Mark) -> None:
    """Draw a citrus half with broad radial gaps."""
    mark.oval((11, 16, 89, 91))
    mark.box((8, 11, 92, 46), 0, cut=True)
    mark.box((11, 39, 89, 48), 4)
    mark.poly((18, 53), (45, 53), (29, 70), cut=True)
    mark.poly((46, 60), (46, 82), (34, 76), cut=True)
    mark.poly((54, 60), (66, 76), (54, 82), cut=True)
    mark.poly((55, 53), (82, 53), (71, 70), cut=True)
    mark.poly((42, 32), (46, 21), (60, 15), (75, 16), (66, 27), (54, 32))


def _pear_pair(mark: _Mark) -> None:
    """Draw two pears with different heights and a clear separation."""
    mark.oval((13, 45, 54, 87))
    mark.oval((21, 26, 46, 66))
    mark.poly((31, 33), (29, 14), (35, 13), (38, 33))
    mark.poly((33, 22), (40, 13), (54, 14), (47, 22))
    mark.oval((58, 57, 89, 87))
    mark.oval((64, 42, 83, 71))
    mark.poly((70, 47), (71, 34), (76, 33), (76, 48))


def _carrot_bunch(mark: _Mark) -> None:
    """Draw two diagonal carrots with chunky stems and carved notches."""
    mark.poly((39, 40), (57, 57), (18, 86), (14, 84))
    mark.poly((63, 44), (82, 56), (46, 87), (42, 84))
    mark.poly((40, 40), (37, 22), (45, 27), (49, 39), (53, 17), (61, 23), (54, 44))
    mark.poly((64, 45), (60, 29), (67, 31), (72, 42), (81, 21), (88, 26), (80, 47))
    mark.poly((36, 48), (46, 54), (32, 55), cut=True)
    mark.poly((60, 52), (71, 58), (55, 59), cut=True)


def _wheat_sheaf(mark: _Mark) -> None:
    """Draw a tapered sheaf with three solid grain heads."""
    mark.poly(
        (45, 87),
        (25, 52),
        (32, 47),
        (49, 76),
        (46, 36),
        (54, 36),
        (54, 76),
        (69, 46),
        (76, 50),
        (56, 88),
    )
    mark.oval((41, 12, 59, 44))
    mark.poly((32, 55), (19, 48), (14, 31), (27, 34), (36, 45))
    mark.poly((68, 55), (81, 48), (86, 31), (73, 34), (64, 45))
    mark.box((36, 72, 64, 81), 2)


def _market_tote(mark: _Mark) -> None:
    """Draw a reusable grocery tote with a leaf cut from the front."""
    mark.box((31, 11, 69, 51), 17)
    mark.box((39, 20, 61, 49), 10, cut=True)
    mark.box((16, 38, 84, 87), 7)
    mark.oval((35, 57, 61, 75), cut=True)
    mark.poly((42, 73), (51, 57), (70, 51), (65, 65), (55, 74), cut=True)
    mark.poly((37, 78), (56, 62), (53, 68), (40, 81), cut=True)


def _bread_basket(mark: _Mark) -> None:
    """Draw a scored round loaf inside a wide basket."""
    mark.oval((16, 18, 84, 72))
    mark.poly((30, 48), (40, 34), (50, 30), (45, 41), (36, 48), cut=True)
    mark.poly((48, 53), (58, 36), (70, 33), (64, 46), (54, 53), cut=True)
    mark.box((8, 69, 92, 73), 0, cut=True)
    mark.box((9, 59, 91, 68), 3)
    mark.poly((14, 73), (86, 73), (78, 86), (22, 86))
    mark.box((36, 77, 64, 82), 2, cut=True)


def _mushroom_pair(mark: _Mark) -> None:
    """Draw two mushrooms with broad caps and short stems."""
    mark.oval((10, 22, 58, 67))
    mark.box((8, 46, 60, 69), 0, cut=True)
    mark.box((12, 43, 56, 54), 5)
    mark.box((27, 52, 40, 77), 4)
    mark.oval((57, 39, 90, 73))
    mark.box((56, 57, 91, 74), 0, cut=True)
    mark.box((58, 54, 89, 64), 4)
    mark.box((68, 62, 79, 77), 4)
    mark.box((13, 77, 87, 84), 3)


def _grape_cluster(mark: _Mark) -> None:
    """Draw a tapered bunch of six grapes under a broad leaf."""
    for x, y in ((29, 42), (50, 42), (71, 42), (39, 61), (61, 61), (50, 80)):
        mark.oval((x - 9, y - 9, x + 9, y + 9))
    mark.poly((47, 33), (47, 19), (54, 14), (68, 14), (68, 20), (55, 20), (53, 33))
    mark.poly((46, 27), (38, 26), (29, 13), (43, 15), (51, 23))


def _farm_stand(mark: _Mark) -> None:
    """Draw a market stall with a scalloped roof and a small apple in the window."""
    mark.poly((13, 35), (24, 16), (76, 16), (87, 35), (87, 41), (13, 41))
    mark.poly((37, 20), (43, 20), (39, 34), (32, 34), cut=True)
    mark.poly((57, 20), (63, 20), (68, 34), (61, 34), cut=True)
    for x in (21, 40, 60, 79):
        mark.oval((x - 8, 33, x + 8, 49))
    mark.box((19, 43, 26, 78), 1)
    mark.box((74, 43, 81, 78), 1)
    mark.oval((38, 56, 52, 73))
    mark.oval((48, 56, 62, 73))
    mark.poly((49, 58), (51, 51), (60, 49), (57, 55))
    mark.box((13, 74, 87, 85), 3)


_MARKS: tuple[tuple[str, Callable[[_Mark], None]], ...] = (
    ("apple-crate", _apple_crate),
    ("citrus-wedge", _citrus_wedge),
    ("pear-pair", _pear_pair),
    ("carrot-bunch", _carrot_bunch),
    ("wheat-sheaf", _wheat_sheaf),
    ("market-tote", _market_tote),
    ("bread-basket", _bread_basket),
    ("mushroom-pair", _mushroom_pair),
    ("grape-cluster", _grape_cluster),
    ("farm-stand", _farm_stand),
)


def _draw_sheet(images: dict[str, Image.Image]) -> Image.Image:
    """Show the marks at native and small print sizes."""
    sheet = Image.new("RGBA", (840, 440), "white")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=14)
    for index, (name, image) in enumerate(images.items()):
        center_x = index % 5 * 168 + 84
        top = index // 5 * 220 + 12
        sheet.alpha_composite(image, (center_x - _SIZE // 2, top))
        draw.text((center_x, top + 141), name.replace("-", " "), anchor="mt", fill=_INK, font=font)
        small = image.resize((32, 32), Image.Resampling.LANCZOS)
        sheet.alpha_composite(small, (center_x - 16, top + 164))
    return sheet.convert("RGB")


def main() -> None:
    """Write the individual PNGs and optionally a labeled review sheet."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=resources_root() / "logos")
    parser.add_argument("--preview", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    images = {}
    for name, draw_mark in _MARKS:
        mark = _Mark()
        draw_mark(mark)
        image = mark.image()
        image.save(args.output / f"{name}.png", optimize=True)
        images[name] = image
    if args.preview:
        _draw_sheet(images).save(args.preview)


if __name__ == "__main__":
    main()
