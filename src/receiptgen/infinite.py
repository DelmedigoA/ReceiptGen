"""Bind a sampled receipt design to a coherent transaction and typeset it."""

from __future__ import annotations

import random
from decimal import ROUND_HALF_UP, Decimal
from functools import cache
from pathlib import Path

from PIL import Image

from .canvas import Canvas
from .catalog import Catalog, FontBook
from .config import ReceiptConfig
from .content import build_receipt_data
from .fonts import require_glyph_coverage, text_from_values
from .infinite_renderer import InfiniteRenderer
from .layout import InfiniteLayout, LayoutConfig, LayoutPreset
from .models import LineItem, ReceiptData
from .resources import language_dir
from .semantics import build_semantic_data

_FONT_FILES = {
    "english": (
        "fast_food/fonts/ShareTechMono-Regular.ttf",
        "fast_food/fonts/IBMPlexMono-Regular.ttf",
        "restaurant/fonts/TillCheckMono-Regular.ttf",
    ),
    "hebrew": (
        "fast_food/fonts/Assistant[wght].ttf",
        "fonts/Heebo-Regular.ttf",
        "fonts/DavidLibre-Regular.ttf",
    ),
}


@cache
def _hebrew_menu(max_length: int) -> Catalog:
    """Load the existing Hebrew fast-food catalogue."""
    return Catalog.load("hebrew/fast_food", max_product_name_length=max_length)


def _transaction_config(config: ReceiptConfig, layout: InfiniteLayout) -> ReceiptConfig:
    """Carry explicit item counts into the selected transaction's defaults."""
    overrides = {}
    if layout.transaction_preset is LayoutPreset.THERMAL:
        overrides.update(min_items=4, max_items=12)
    if config.model_fields_set & {"min_items", "max_items"}:
        overrides.update(min_items=config.min_items, max_items=config.max_items)
    if "max_product_name_length" in config.model_fields_set:
        overrides["max_product_name_length"] = config.max_product_name_length

    english = layout.language == "english"
    return ReceiptConfig(
        layout=LayoutConfig(preset=layout.transaction_preset),
        language=layout.language,
        direction="ltr" if english else "rtl",
        faker_locale="en_US" if english else "he_IL",
        **overrides,
    )


def _hebrew_fast_food_data(config: ReceiptConfig, seed: int) -> ReceiptData:
    """Reuse the localized order generator with a consistent price per menu item."""
    data = build_receipt_data(
        config,
        _hebrew_menu(config.max_product_name_length),
        random.Random(f"{seed}:infinite:transaction"),
        LayoutPreset.FAST_FOOD_HEBREW,
    )
    prices: dict[str, int] = {}
    upgrade_prices: dict[str, int] = {}
    items: list[LineItem] = []
    subtotal_cents = 0
    for item in data.items:
        quantity = int(item.quantity)
        unit_cents = prices.setdefault(item.name, round(item.unit_price * 100))
        total_cents = unit_cents * quantity
        modifiers = []
        for modifier in item.modifiers:
            if modifier.total is not None:
                upgrade_cents = upgrade_prices.setdefault(
                    modifier.name, round(modifier.total * 100 / quantity)
                )
                charge_cents = upgrade_cents * quantity
                subtotal_cents += charge_cents
                modifier = modifier.model_copy(update={"total": charge_cents / 100})
            modifiers.append(modifier)
        items.append(
            item.model_copy(
                update={
                    "unit_price": unit_cents / 100,
                    "total": total_cents / 100,
                    "modifiers": tuple(modifiers),
                },
            ),
        )
        subtotal_cents += total_cents

    tax_cents = int(
        (subtotal_cents * Decimal(str(data.vat_rate))).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        )
    )
    return data.model_copy(
        update={
            "items": tuple(items),
            "subtotal": subtotal_cents / 100,
            "vat": tax_cents / 100,
            "total": (subtotal_cents + tax_cents) / 100,
        },
    )


def render_infinite(
    config: ReceiptConfig,
    layout: InfiniteLayout,
    seed: int,
    *,
    fonts: FontBook | None,
    font_path: Path | None = None,
) -> tuple[ReceiptData, Image.Image]:
    """Render one reusable design independently of the transaction's random draws."""
    transaction_config = _transaction_config(config, layout)
    if layout.transaction_preset is LayoutPreset.FAST_FOOD_HEBREW:
        data = _hebrew_fast_food_data(transaction_config, seed)
    else:
        data = build_semantic_data(transaction_config, None, seed, layout.transaction_preset)

    if font_path is None:
        if fonts is None:
            font_path = (
                language_dir(layout.language) / _FONT_FILES[layout.language][layout.font_index]
            )
        else:
            font_path = fonts.paths[layout.font_index % len(fonts.paths)]
    currency = "₪" if layout.language == "hebrew" else "$"
    require_glyph_coverage(
        font_path, text_from_values(data.as_dict()) + currency + "0123456789.,:-/()"
    )
    canvas = Canvas(
        width=layout.width,
        height=layout.height,
        font_path=font_path,
        direction=transaction_config.direction,
    )
    InfiniteRenderer(data, layout, canvas).render()
    return data, canvas.image
