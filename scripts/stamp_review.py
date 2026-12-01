"""Render the fast-food stamp comparison sheets used for visual review."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from receiptgen import (
    FastFoodConfig,
    LayoutConfig,
    NoiseConfig,
    PhotoConfig,
    ReceiptConfig,
    ReceiptGenerator,
    RotationConfig,
)
from receiptgen import fast_food_art as art
from receiptgen.resources import language_dir

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "proposals" / "stamps"
FONT_PATH = language_dir("english") / "fast_food" / "fonts" / "ShareTechMono-Regular.ttf"
SEED = 22
ITEMS = 7


def render(*, overrides: dict[str, object] | None, seed: int = SEED) -> Image.Image:
    """Render one flat fast-food receipt with the stamps variation on."""
    art.STAMP_OVERRIDES = overrides
    try:
        config = ReceiptConfig(
            layout=LayoutConfig.fast_food(),
            noise=NoiseConfig(enabled=False),
            rotation=RotationConfig(enabled=False),
            photo=PhotoConfig(enabled=False),
            fast_food=FastFoodConfig(
                font="share-tech-mono",
                variations=("stamps",),
            ),
            min_items=ITEMS,
            max_items=ITEMS,
        )
        return ReceiptGenerator(config).generate(seed=seed).image
    finally:
        art.STAMP_OVERRIDES = None


def render_baseline() -> Image.Image:
    """Render the current fixed two stamps for comparison."""
    config = ReceiptConfig(
        layout=LayoutConfig.fast_food(),
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
        photo=PhotoConfig(enabled=False),
        fast_food=FastFoodConfig(font="share-tech-mono", variations=()),
        min_items=ITEMS,
        max_items=ITEMS,
    )
    return ReceiptGenerator(config).generate(seed=SEED).image


def header(image: Image.Image) -> Image.Image:
    """Crop the paper header where the stamps sit, at 2x."""
    width = image.width
    crop = image.crop((0, 0, width, round(width * 0.60)))
    return crop.resize((crop.width * 2, crop.height * 2), Image.Resampling.LANCZOS)


def thumbnail(image: Image.Image, width: int = 220) -> Image.Image:
    """Scale a full receipt to a contact-sheet thumbnail."""
    scale = width / image.width
    return image.resize((width, round(image.height * scale)), Image.Resampling.LANCZOS)


def label(text: str, width: int, size: int = 18) -> Image.Image:
    """Build a one-line caption strip."""
    font = ImageFont.truetype(str(FONT_PATH), size)
    strip = Image.new("RGB", (width, size + 12), "white")
    ImageDraw.Draw(strip).text((6, 4), text, font=font, fill=(30, 30, 30))
    return strip


def sheet(
    title: str,
    entries: list[tuple[str, Image.Image]],
    columns: int,
    *,
    pad: int = 10,
) -> Image.Image:
    """Compose labeled images into a grid with a title."""
    cell_w = max(image.width for _, image in entries)
    rows = [entries[index : index + columns] for index in range(0, len(entries), columns)]
    cell_h = max(image.height for _, image in entries) + 38
    heading_font = ImageFont.truetype(str(FONT_PATH), 30)
    width = pad + columns * (cell_w + pad)
    height = pad + 46 + len(rows) * (cell_h + pad)
    page = Image.new("RGB", (width, height), (238, 238, 234))
    draw = ImageDraw.Draw(page)
    draw.text((pad, pad), title, font=heading_font, fill=(20, 20, 20))
    for row_index, row in enumerate(rows):
        top = pad + 46 + row_index * (cell_h + pad)
        for column_index, (caption, image) in enumerate(row):
            left = pad + column_index * (cell_w + pad)
            page.paste(image, (left, top))
            page.paste(label(caption, cell_w), (left, top + image.height))
    return page


def before_after() -> Image.Image:
    """Build the before/after panel used in the pull request."""
    before = render_baseline()
    after = render(overrides=None, seed=SEED)
    panel_w = 430
    before_small = thumbnail(before, panel_w)
    after_small = thumbnail(after, panel_w)
    before_crop = header(before)
    after_crop = header(after)
    crop_w = panel_w
    before_crop = before_crop.resize(
        (crop_w, round(before_crop.height * crop_w / before_crop.width)),
        Image.Resampling.LANCZOS,
    )
    after_crop = after_crop.resize(
        (crop_w, round(after_crop.height * crop_w / after_crop.width)),
        Image.Resampling.LANCZOS,
    )
    gap = 14
    left = 16
    top = 62
    width = left * 2 + panel_w * 2 + gap
    height = top + max(before_small.height, after_small.height) + 46 + before_crop.height + 16
    page = Image.new("RGB", (width, height), (238, 238, 234))
    draw = ImageDraw.Draw(page)
    heading = ImageFont.truetype(str(FONT_PATH), 30)
    draw.text((left, 14), "Fast-food stamps — before and after", font=heading, fill=(20, 20, 20))
    for index, (name, full_image, crop_image) in enumerate(
        (
            ("BEFORE — fixed pair, variations=()", before_small, before_crop),
            ("AFTER — stamps variation, seed 22", after_small, after_crop),
        )
    ):
        x = left + index * (panel_w + gap)
        page.paste(full_image, (x, top))
        page.paste(label(name, panel_w), (x, top + full_image.height))
        crop_top = top + max(before_small.height, after_small.height) + 40
        page.paste(crop_image, (x, crop_top))
    return page


def main() -> None:
    """Write every comparison sheet to the review folder."""
    OUT.mkdir(parents=True, exist_ok=True)

    before_after().save(OUT / "before-after.png")

    overview_entries: list[tuple[str, Image.Image]] = [
        ("current fixed pair (baseline)", header(render_baseline())),
    ]
    for seed in (20, 22, 31, 47, 58):
        overview_entries.append(
            (f"stamps on · seed {seed}", header(render(overrides=None, seed=seed)))
        )
    sheet("Fast-food stamps — current look vs. natural variation", overview_entries, 3).save(
        OUT / "overview.png"
    )

    counts = [
        (
            f"count {count}",
            header(
                render(
                    overrides={
                        "count": count,
                        "kind": "burger",
                        "palette": "red-gold",
                        "stock": "cream",
                        "perforated": False,
                        "wear": 0.0,
                    }
                )
            ),
        )
        for count in (1, 2, 3, 4)
    ]
    sheet("Pick a stamp count", counts, 2).save(OUT / "counts.png")

    emblems = [
        (f"emblem: {kind}", header(render(overrides={"count": 2, "kind": kind})))
        for kind in art.STAMP_KINDS
    ]
    sheet("Pick an emblem family", emblems, 2).save(OUT / "emblems.png")

    palettes = [
        (f"palette: {palette}", header(render(overrides={"count": 2, "palette": palette})))
        for palette in art.STAMP_PALETTES
    ]
    sheet("Pick a palette", palettes, 3).save(OUT / "palettes.png")

    stock_edges = [
        (caption, header(render(overrides=overrides)))
        for caption, overrides in (
            ("cream · plain cut", {"count": 2, "stock": "cream", "perforated": False}),
            ("cream · perforated", {"count": 2, "stock": "cream", "perforated": True}),
            ("warm white · plain", {"count": 2, "stock": "warm-white", "perforated": False}),
            ("kraft · plain", {"count": 2, "stock": "kraft", "perforated": False}),
            ("kraft · perforated", {"count": 2, "stock": "kraft", "perforated": True}),
            ("max wear · kraft", {"count": 2, "stock": "kraft", "wear": 0.12}),
        )
    ]
    sheet("Pick a label stock and edge", stock_edges, 3).save(OUT / "stocks.png")

    natural = [
        (f"seed {seed}", thumbnail(render(overrides=None, seed=seed))) for seed in range(20, 32)
    ]
    sheet("Natural variation across 12 seeds", natural, 6).save(OUT / "natural-batch.png")

    print(f"Wrote review sheets to {OUT}")


if __name__ == "__main__":
    main()
