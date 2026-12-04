"""Facade for building and rendering one receipt."""

from __future__ import annotations

import random
from pathlib import Path

from PIL import Image

from .big_box import BigBoxRenderer
from .cafe import CafeRenderer
from .cafe_note import CafeNoteRenderer
from .canteen import CanteenRenderer
from .canvas import BLACK, Canvas
from .catalog import Catalog
from .closed_bill import ClosedBillRenderer
from .comalito import ComalitoRenderer
from .config import ReceiptConfig
from .content import build_receipt_data
from .fonts import require_glyph_coverage, text_from_values
from .grocery_vat import GroceryVatRenderer
from .kiosk import KioskRenderer
from .layout import Layout, LayoutPreset
from .models import ReceiptData
from .produce import ProduceRenderer
from .renderer import ReceiptRenderer
from .restaurant import RestaurantRenderer
from .restaurant_check import RestaurantCheckRenderer
from .retail import RetailRenderer
from .settled_ticket import SettledTicketRenderer
from .split_seat import SplitSeatRenderer
from .table_service import TableServiceRenderer
from .tea_bar import TeaBarRenderer

_PRESET_RENDERERS = {
    LayoutPreset.CAFE: CafeRenderer,
    LayoutPreset.CAFE_NOTE: CafeNoteRenderer,
    LayoutPreset.CLOSED_BILL: ClosedBillRenderer,
    LayoutPreset.GROCERY_VAT: GroceryVatRenderer,
    LayoutPreset.PRODUCE: ProduceRenderer,
    LayoutPreset.RESTAURANT: RestaurantRenderer,
    LayoutPreset.SETTLED_TICKET: SettledTicketRenderer,
    LayoutPreset.SPLIT_SEAT: SplitSeatRenderer,
}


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
                LayoutPreset.SETTLED_TICKET: 45,
                LayoutPreset.CAFE_NOTE: 28,
                LayoutPreset.CLOSED_BILL: 36,
                LayoutPreset.GROCERY_VAT: 36,
                LayoutPreset.SPLIT_SEAT: 44,
                LayoutPreset.COMALITO: 48,
                LayoutPreset.TEA_BAR: 40,
                LayoutPreset.TABLE_SERVICE: 35,
                LayoutPreset.PRODUCE: 32,
                LayoutPreset.CANTEEN_UK: 39,
                LayoutPreset.BIG_BOX: 26,
                LayoutPreset.KIOSK: 38,
                LayoutPreset.KIOSK_HEBREW: 38,
            }.get(layout.preset, BLACK),
            horizontal_scale={
                LayoutPreset.FAST_FOOD: 0.75,
                LayoutPreset.FAST_FOOD_HEBREW: 0.82,
                LayoutPreset.RESTAURANT: 0.64,
                LayoutPreset.PRODUCE: 0.83,
                LayoutPreset.SETTLED_TICKET: 0.64 if config.language == "english" else 0.78,
                LayoutPreset.CAFE_NOTE: 0.78 if config.language == "english" else 0.9,
                LayoutPreset.SPLIT_SEAT: 0.86 if config.language == "english" else 0.95,
                LayoutPreset.COMALITO: 0.8,
                LayoutPreset.RETAIL: 0.86,
                LayoutPreset.KIOSK: 0.88,
                LayoutPreset.KIOSK_HEBREW: 0.94,
            }.get(layout.preset, 1.0),
        )
        self._data: ReceiptData | None = None

    @property
    def image(self) -> Image.Image:
        """The rendered image."""
        return self._canvas.image

    def _has_explicit_font(self) -> bool:
        """Return whether a caller pinned a curated font for this layout."""
        preset = self._layout.preset
        if preset in (LayoutPreset.FAST_FOOD, LayoutPreset.FAST_FOOD_HEBREW):
            return self._config.fast_food.font is not None
        return {
            LayoutPreset.LEGACY: self._config.legacy_font,
            LayoutPreset.CLASSIC: self._config.classic_font,
            LayoutPreset.THERMAL: self._config.thermal_font,
            LayoutPreset.RESTAURANT: self._config.restaurant_font,
            LayoutPreset.PRODUCE: self._config.produce_font,
        }.get(preset) is not None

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
        currency = "₪" if self._config.direction == "rtl" else "$"
        corpus = text_from_values(data.as_dict()) + currency + "0123456789.,:-/()"
        if self._has_explicit_font():
            require_glyph_coverage(self._canvas.font_path, corpus)
        if self._layout.preset is LayoutPreset.COMALITO:
            ComalitoRenderer(data, self._canvas).render()
        elif self._layout.preset is LayoutPreset.TEA_BAR:
            TeaBarRenderer(
                data,
                self._layout,
                self._canvas,
                language=self._config.language,
            ).render()
        elif self._layout.preset is LayoutPreset.TABLE_SERVICE:
            TableServiceRenderer(data, self._layout, self._canvas).render()
        elif self._layout.preset in (
            LayoutPreset.RESTAURANT_CHECK,
            LayoutPreset.RESTAURANT_CHECK_HEBREW,
        ):
            RestaurantCheckRenderer(
                data,
                self._layout,
                self._canvas,
                language=self._config.language,
            ).render()
        elif self._layout.preset is LayoutPreset.RETAIL:
            RetailRenderer(
                data,
                self._layout,
                self._canvas,
                barcode_font_path=self._barcode_font_path,
                barcode_width=self._config.barcode_width,
            ).render()
        elif self._layout.preset is LayoutPreset.CANTEEN_UK:
            CanteenRenderer(data, self._layout, self._canvas).render()
        elif self._layout.preset is LayoutPreset.BIG_BOX:
            BigBoxRenderer(
                data,
                self._layout,
                self._canvas,
                barcode_width=self._config.barcode_width,
            ).render()
        elif self._layout.preset in (LayoutPreset.KIOSK, LayoutPreset.KIOSK_HEBREW):
            KioskRenderer(data, self._layout, self._canvas).render()
        elif renderer := _PRESET_RENDERERS.get(self._layout.preset):
            renderer(data, self._layout, self._canvas).render()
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
