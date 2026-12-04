"""Render matched, fictional receipt samples for bundled font review."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from urllib.request import urlretrieve

from PIL import Image, ImageDraw, ImageFont

from receiptgen import Catalog, FontBook, ReceiptConfig, ReceiptGenerator
from receiptgen.config import NoiseConfig, RotationConfig, SemanticConfig
from receiptgen.layout import LayoutConfig
from receiptgen.noise import apply_noise
from receiptgen.rotation import apply_rotation

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "font-comparison"
TEMP_CANDIDATES = Path("/tmp/receiptgen-font-candidates")
SEED = 73421
PAPER_WIDTH = 258
CARD_PADDING = 22
CARD_WIDTH = PAPER_WIDTH * 2 + 3 * CARD_PADDING
CARD_HEIGHT = 700


@dataclass(frozen=True)
class Candidate:
    """One font path and its printed label."""

    name: str
    path: Path
    source: str | None = None


def _english_candidates() -> tuple[Candidate, ...]:
    """Return English candidates already bundled or downloaded from official sources."""
    base = ROOT / "src" / "receiptgen" / "resources" / "english"
    return (
        Candidate("Courier", base / "fonts" / "cour.ttf"),
        Candidate("Share Tech Mono", base / "fast_food" / "fonts" / "ShareTechMono-Regular.ttf"),
        Candidate("Till Mono", base / "fast_food" / "fonts" / "TillMono-Regular.ttf"),
        Candidate("Till Check Mono", base / "restaurant" / "fonts" / "TillCheckMono-Regular.ttf"),
        Candidate("IBM Plex Mono", base / "fast_food" / "fonts" / "IBMPlexMono-Regular.ttf"),
        Candidate(
            "VT323",
            TEMP_CANDIDATES / "VT323-Regular.ttf",
            "https://raw.githubusercontent.com/google/fonts/main/ofl/vt323/VT323-Regular.ttf",
        ),
        Candidate(
            "Noto Sans Mono",
            base / "fast_food" / "fonts" / "NotoSansMono[wdth,wght].ttf",
        ),
        Candidate(
            "Spleen 8x16",
            TEMP_CANDIDATES / "spleen-8x16.ttf",
            "https://raw.githubusercontent.com/amcchord/fonts-for-e-ink/main/fonts/spleen/spleen-8x16.ttf",
        ),
    )


def _degraded(image: Image.Image, seed: int) -> Image.Image:
    """Apply fixed scanner noise and rotation to a clean receipt."""
    noisy = apply_noise(
        image.copy(),
        NoiseConfig(enabled=True, probability=0.24, letterpress_probability=0.25),
        seed=seed,
    )
    return apply_rotation(
        noisy,
        RotationConfig(enabled=True, max_angle=1.5, perspective_probability=0.15),
        seed=seed ^ 0x9E3779B1,
    )


def _draw_glyph_crop(
    draw: ImageDraw.ImageDraw,
    candidate: Candidate,
    *,
    language: str,
    x: int,
    y: int,
) -> None:
    """Draw an identical labeled crop so common glyphs can be compared directly."""
    font = ImageFont.truetype(str(candidate.path), 25)
    sample = "חלב 012345 ₪ 8.90" if language == "hebrew" else "MILK 012345 $ 8.90"
    draw.text(
        (x, y),
        sample,
        font=font,
        fill=(15, 15, 15),
        direction="rtl" if language == "hebrew" else "ltr",
        language="he" if language == "hebrew" else "en",
    )


def _card(
    candidate: Candidate,
    clean: Image.Image,
    degraded: Image.Image,
    *,
    language: str,
) -> Image.Image:
    """Build a side-by-side card with matched glyphs and full receipts."""
    card = Image.new("RGB", (CARD_WIDTH, CARD_HEIGHT), "#f2f1ed")
    draw = ImageDraw.Draw(card)
    label_font = ROOT / "src" / "receiptgen" / "resources" / "english" / "fonts" / "cour.ttf"
    heading = ImageFont.truetype(str(label_font), 18)
    small = ImageFont.truetype(str(label_font), 14)
    draw.text((CARD_PADDING, 12), candidate.name, font=heading, fill="#171717")
    _draw_glyph_crop(draw, candidate, language=language, x=CARD_PADDING, y=43)
    top = 88
    draw.text((CARD_PADDING, top), "Clean", font=small, fill="#555555")
    draw.text((CARD_PADDING * 2 + PAPER_WIDTH, top), "Degraded", font=small, fill="#555555")
    for index, image in enumerate((clean, degraded)):
        preview = image.convert("RGB")
        resized_height = round(preview.height * PAPER_WIDTH / preview.width)
        preview = preview.resize((PAPER_WIDTH, resized_height), Image.Resampling.LANCZOS)
        x = CARD_PADDING + index * (PAPER_WIDTH + CARD_PADDING)
        y = top + 22
        card.paste(preview, (x, y))
    return card


def _render_language(language: str, candidates: tuple[Candidate, ...]) -> None:
    """Render all candidate fonts with one seed, transaction, and preset."""
    english = language == "english"
    layout = LayoutConfig.thermal() if english else LayoutConfig.classic()
    config = ReceiptConfig(
        layout=layout,
        language=language,
        faker_locale="en_US" if english else "he_IL",
        direction="ltr" if english else "rtl",
        min_items=5,
        max_items=5,
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
        semantic=SemanticConfig(enabled=True),
    )
    catalog_language = "english" if english else "hebrew"
    catalog = Catalog.load(
        catalog_language,
        max_product_name_length=config.max_product_name_length,
    )
    base_data = None
    cards: list[Image.Image] = []
    entries = []
    for candidate in candidates:
        if not candidate.path.is_file() and candidate.source is not None:
            candidate.path.parent.mkdir(parents=True, exist_ok=True)
            urlretrieve(candidate.source, candidate.path)
        if not candidate.path.is_file():
            raise FileNotFoundError(candidate.path)
        receipt = ReceiptGenerator(
            config,
            seed=SEED,
            catalog=catalog,
            fonts=FontBook((candidate.path,)),
        ).generate(seed=SEED)
        data = receipt.data.model_dump(mode="json")
        if base_data is None:
            base_data = data
        elif data != base_data:
            raise AssertionError(f"receipt content changed for {candidate.name}")
        clean = receipt.image.convert("RGB")
        degraded = _degraded(clean, SEED)
        cards.append(_card(candidate, clean, degraded, language=language))
        relative = candidate.path.relative_to(ROOT) if candidate.path.is_relative_to(ROOT) else None
        entries.append(
            {
                "name": candidate.name,
                "font_file": str(relative) if relative else str(candidate.path),
                "source": candidate.source,
            }
        )

    columns = 2
    rows = (len(cards) + columns - 1) // columns
    sheet = Image.new(
        "RGB",
        (CARD_WIDTH * columns + CARD_PADDING, CARD_HEIGHT * rows + CARD_PADDING),
        "white",
    )
    for index, card in enumerate(cards):
        x = CARD_PADDING + (index % columns) * CARD_WIDTH
        y = CARD_PADDING + (index // columns) * CARD_HEIGHT
        sheet.paste(card, (x, y))
    OUTPUT.mkdir(parents=True, exist_ok=True)
    sheet.save(OUTPUT / f"{language}.png", optimize=True)
    (OUTPUT / f"{language}.json").write_text(
        json.dumps(
            {
                "seed": SEED,
                "language": language,
                "preset": layout.preset.value,
                "items": 5,
                "font_candidates": entries,
                "degradation": {
                    "noise_probability": 0.24,
                    "letterpress_probability": 0.25,
                    "rotation_angle": 1.5,
                    "perspective_probability": 0.15,
                    "seed_rule": "same receipt seed for every candidate",
                },
                "receipt_data": base_data,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def main() -> None:
    """Create the English comparison sheet and replay record."""
    _render_language("english", _english_candidates())


if __name__ == "__main__":
    main()
