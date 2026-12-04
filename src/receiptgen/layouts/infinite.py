"""Render a sampled English receipt design as a variable-length document."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from ..config import ReceiptConfig
from ..data.catalog import FontBook
from ..data.fonts import require_glyph_coverage, text_from_values
from ..data.resources import resource_dir
from ..data.semantics import build_semantic_data
from ..layout import InfiniteLayout, LayoutConfig
from ..models import ReceiptData
from ..rendering.canvas import Canvas
from .infinite_renderer import InfiniteRenderer

_FONT_FILES = (
    "fast_food/fonts/ShareTechMono-Regular.ttf",
    "fast_food/fonts/IBMPlexMono-Regular.ttf",
    "restaurant/fonts/TillCheckMono-Regular.ttf",
)


def _transaction_config(config: ReceiptConfig, layout: InfiniteLayout) -> ReceiptConfig:
    """Apply the sampled transaction family's defaults and explicit overrides."""
    overrides = {}
    for field in ("min_items", "max_items", "max_product_name_length", "vat_rate"):
        if field in config.model_fields_set:
            overrides[field] = getattr(config, field)
    return ReceiptConfig(layout=LayoutConfig(preset=layout.transaction_preset), **overrides)


def render_infinite(
    config: ReceiptConfig,
    layout: InfiniteLayout,
    seed: int,
    *,
    fonts: FontBook | None,
    font_path: Path | None = None,
) -> tuple[ReceiptData, Image.Image]:
    """Render one reusable design with a seeded semantic transaction."""
    transaction_config = _transaction_config(config, layout)
    data = build_semantic_data(transaction_config, None, seed, layout.transaction_preset)
    if font_path is None:
        font_path = (
            fonts.paths[layout.font_index % len(fonts.paths)]
            if fonts is not None
            else resource_dir("english") / _FONT_FILES[layout.font_index]
        )
    require_glyph_coverage(font_path, text_from_values(data.as_dict()) + "$0123456789.,:-/()")
    canvas = Canvas(
        width=layout.width,
        height=layout.height,
        font_path=font_path,
        direction="ltr",
    )
    InfiniteRenderer(data, layout, canvas).render()
    return data, canvas.image
