"""Facade for building and rendering one receipt."""

from __future__ import annotations

import random
from pathlib import Path

from PIL import Image

from .canvas import BLACK, Canvas
from .catalog import Catalog
from .config import ReceiptConfig
from .content import build_receipt_data
from .kiosk import KioskRenderer
from .layout import Layout, LayoutPreset
from .models import ReceiptData
from .produce import ProduceRenderer
from .renderer import ReceiptRenderer
from .restaurant import RestaurantRenderer


class Receipt:
    """Generate the content for one receipt and render its layout."""

    _config: ReceiptConfig
    _catalog: Catalog | None
    _rng: random.Random
    _layout: Layout
    _canvas: Canvas
    _barcode_font_path: Path
    _data: ReceiptData | None
    _seed: int | None

    def __init__(
        self,
        config: ReceiptConfig,
        catalog: Catalog | None,
        rng: random.Random,
        *,
        layout: Layout,
        font_path: Path,
        barcode_font_path: Path | None = None,
        seed: int | None = None,
        variation_seed: int | None = None,
    ) -> None:
        """Create a canvas sized by ``layout`` and store generation inputs."""
        self._config = config
        self._catalog = catalog
        self._rng = rng
        self._seed = seed
        self._variation_seed = variation_seed
        self._layout = layout
        self._barcode_font_path = barcode_font_path or font_path
        self._canvas = Canvas(
            width=layout.width,
            height=layout.height,
            font_path=font_path,
            direction=config.direction,
            ink={
                LayoutPreset.RESTAURANT: 55,
                LayoutPreset.PRODUCE: 32,
                LayoutPreset.KIOSK: 38,
                LayoutPreset.KIOSK_HEBREW: 38,
            }.get(layout.preset, BLACK),
            horizontal_scale={
                LayoutPreset.FAST_FOOD: 0.75,
                LayoutPreset.FAST_FOOD_HEBREW: 0.82,
                LayoutPreset.RESTAURANT: 0.64,
                LayoutPreset.PRODUCE: 0.83,
                LayoutPreset.KIOSK: 0.88,
                LayoutPreset.KIOSK_HEBREW: 0.94,
            }.get(layout.preset, 1.0),
        )
        self._data: ReceiptData | None = None

    @property
    def image(self) -> Image.Image:
        """The rendered image."""
        return self._canvas.image

    def render(self) -> ReceiptData:
        """Build all receipt values, draw the selected sections, and crop."""
        if self._data is not None:
            return self._data

        data = build_receipt_data(
            self._config,
            self._catalog,
            self._rng,
            self._layout.preset,
            seed=self._seed,
        )
        if self._layout.preset is LayoutPreset.RESTAURANT:
            RestaurantRenderer(data, self._layout, self._canvas).render()
        elif self._layout.preset is LayoutPreset.PRODUCE:
            ProduceRenderer(data, self._layout, self._canvas).render()
        elif self._layout.preset in (LayoutPreset.KIOSK, LayoutPreset.KIOSK_HEBREW):
            KioskRenderer(data, self._layout, self._canvas).render()
        else:
            ReceiptRenderer(
                data,
                self._layout,
                self._config,
                self._rng,
                self._canvas,
                barcode_font_path=self._barcode_font_path,
                variation_seed=self._variation_seed,
            ).render()
        self._data = data
        return data
