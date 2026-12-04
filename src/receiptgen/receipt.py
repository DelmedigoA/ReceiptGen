"""Build the data and image for one concrete receipt layout."""

from __future__ import annotations

import random
from pathlib import Path

from PIL import Image

from .config import ReceiptConfig
from .data.catalog import Catalog
from .layout import Layout, LayoutPreset
from .layouts.bbq import BbqRenderer
from .layouts.big_box import BigBoxRenderer
from .layouts.cafe import CafeRenderer
from .layouts.cafe_note import CafeNoteRenderer
from .layouts.canteen import CanteenRenderer
from .layouts.closed_bill import ClosedBillRenderer
from .layouts.comalito import ComalitoRenderer
from .layouts.content import build_receipt_data
from .layouts.fuel import FuelRenderer
from .layouts.grocery_vat import GroceryVatRenderer
from .layouts.kiosk import KioskRenderer
from .layouts.pharmacy import PharmacyRenderer
from .layouts.produce import ProduceRenderer
from .layouts.restaurant import RestaurantRenderer
from .layouts.restaurant_check import RestaurantCheckRenderer
from .layouts.retail import RetailRenderer
from .layouts.settled_ticket import SettledTicketRenderer
from .layouts.split_seat import SplitSeatRenderer
from .layouts.table_service import TableServiceRenderer
from .layouts.tea_bar import TeaBarRenderer
from .layouts.warehouse import WarehouseRenderer
from .models import ReceiptData
from .rendering.canvas import BLACK, Canvas
from .rendering.renderer import ReceiptRenderer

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
    """Create receipt data and render it with the selected family renderer."""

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
        """Prepare the receipt's content and renderer from the selected layout."""
        self._config = config
        self._catalog = catalog
        self._rng = rng
        self._seed = seed
        self._variation_seed = variation_seed
        self._layout = layout
        self._barcode_font_path = barcode_font_path or font_path
        ink = {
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
            LayoutPreset.CANTEEN_UK: 39,
            LayoutPreset.BIG_BOX: 26,
            LayoutPreset.KIOSK: 38,
        }.get(layout.preset, BLACK)
        horizontal_scale = {
            LayoutPreset.FAST_FOOD: 0.75,
            LayoutPreset.RESTAURANT: 0.64,
            LayoutPreset.PRODUCE: 0.83,
            LayoutPreset.SETTLED_TICKET: 0.64,
            LayoutPreset.CAFE_NOTE: 0.78,
            LayoutPreset.SPLIT_SEAT: 0.86,
            LayoutPreset.COMALITO: 0.8,
            LayoutPreset.RETAIL: 0.86,
            LayoutPreset.KIOSK: 0.88,
        }.get(layout.preset, 1.0)
        self._canvas = Canvas(
            width=layout.width,
            height=layout.height,
            font_path=font_path,
            direction="ltr",
            ink=ink,
            horizontal_scale=horizontal_scale,
        )
        self._data: ReceiptData | None = None

    @property
    def image(self) -> Image.Image:
        """Return the rendered image."""
        return self._canvas.image

    def render(self) -> ReceiptData:
        """Build all values, render one layout, and return its metadata."""
        if self._data is not None:
            return self._data
        data = build_receipt_data(
            self._config,
            self._catalog,
            self._rng,
            self._layout.preset,
            seed=self._seed,
        )
        if self._layout.preset is LayoutPreset.COMALITO:
            ComalitoRenderer(data, self._canvas).render()
        elif self._layout.preset is LayoutPreset.TEA_BAR:
            TeaBarRenderer(data, self._layout, self._canvas).render()
        elif self._layout.preset is LayoutPreset.TABLE_SERVICE:
            TableServiceRenderer(data, self._layout, self._canvas).render()
        elif self._layout.preset is LayoutPreset.RESTAURANT_CHECK:
            RestaurantCheckRenderer(data, self._layout, self._canvas).render()
        elif self._layout.preset is LayoutPreset.RETAIL:
            RetailRenderer(
                data,
                self._layout,
                self._canvas,
                barcode_font_path=self._barcode_font_path,
                barcode_width=self._config.barcode_width,
            ).render()
        elif self._layout.preset is LayoutPreset.BBQ:
            BbqRenderer(data, self._layout, self._canvas).render()
        elif self._layout.preset is LayoutPreset.FUEL:
            FuelRenderer(data, self._layout, self._canvas).render()
        elif self._layout.preset is LayoutPreset.PHARMACY:
            PharmacyRenderer(
                data,
                self._layout,
                self._canvas,
                barcode_font_path=self._barcode_font_path,
                barcode_width=self._config.barcode_width,
            ).render()
        elif self._layout.preset is LayoutPreset.WAREHOUSE:
            WarehouseRenderer(data, self._layout, self._canvas).render()
        elif self._layout.preset is LayoutPreset.CANTEEN_UK:
            CanteenRenderer(data, self._layout, self._canvas).render()
        elif self._layout.preset is LayoutPreset.BIG_BOX:
            BigBoxRenderer(
                data,
                self._layout,
                self._canvas,
                barcode_width=self._config.barcode_width,
            ).render()
        elif self._layout.preset is LayoutPreset.KIOSK:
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
