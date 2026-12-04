"""Draw the fictional Cinder Fig Kitchen mark as a transparent PNG."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "src/receiptgen/resources/logos/cinder-fig.png"
SCALE = 4
INK = (36, 36, 35, 255)
PAPER = (255, 255, 251, 255)


def draw_mark() -> Image.Image:
    """Return an antialiased fig silhouette on a transparent background."""
    image = Image.new("RGBA", (112 * SCALE, 108 * SCALE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    scale = SCALE

    draw.ellipse((31 * scale, 30 * scale, 81 * scale, 95 * scale), fill=INK)
    draw.polygon(
        ((56 * scale, 12 * scale), (39 * scale, 44 * scale), (73 * scale, 44 * scale)),
        fill=INK,
    )
    draw.polygon(
        (
            (61 * scale, 23 * scale),
            (78 * scale, 8 * scale),
            (101 * scale, 13 * scale),
            (89 * scale, 31 * scale),
            (70 * scale, 39 * scale),
        ),
        fill=INK,
    )
    draw.line(
        ((58 * scale, 24 * scale), (56 * scale, 8 * scale)),
        fill=INK,
        width=4 * scale,
    )
    draw.line(
        (
            (47 * scale, 55 * scale),
            (48 * scale, 66 * scale),
            (55 * scale, 75 * scale),
            (64 * scale, 80 * scale),
        ),
        fill=PAPER,
        width=3 * scale,
        joint="curve",
    )
    return image.resize((336, 324), Image.Resampling.LANCZOS)


def main() -> None:
    """Write the reproducible logo asset to the package resources."""
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    draw_mark().save(OUTPUT, format="PNG", optimize=True)


if __name__ == "__main__":
    main()
