"""Draw receipt data using a concrete layout.

The renderer only reads :class:`~receiptgen.models.ReceiptData`; it never
generates content. Section order therefore has no effect on totals, and any
section can be omitted or moved without corrupting the receipt.
"""

from __future__ import annotations

import random
from pathlib import Path
from typing import Final

from .canvas import Canvas
from .config import ReceiptConfig
from .layout import Layout, LayoutPreset, Section
from .models import LineItem, ReceiptData

_RECEIPT_ID_LABELS: Final[tuple[str, ...]] = (
    "קבלה:",
    "-קב'",
    "מס' חשבון קבלה",
    "מספר חשבון",
    "מס' חשבונית",
)
_BRANCH_LABELS: Final[tuple[str, ...]] = (
    "סניף:",
    "-סנ'",
    ":מס סניף",
    ":מס' הסניף",
    "מספר סניף",
)
_CHECKOUT_LABELS: Final[tuple[str, ...]] = (
    "קופה:",
    "-קו'",
    ":מס קופה",
    ":מס' הקופה",
    "מספר קופה",
)
_CLASSIC_COLUMNS: Final[tuple[str, ...]] = ("קוד", "תאור", "כמות")
_LEGACY_COLUMNS: Final[tuple[str, ...]] = ("קוד", "כמות", "סכום")
_COLUMN_FACTORS: Final[tuple[float, ...]] = (1.15, 2.0, 10.0)


class ReceiptRenderer:
    """Draw one :class:`ReceiptData` onto a canvas using ``layout``."""

    def __init__(
        self,
        data: ReceiptData,
        layout: Layout,
        config: ReceiptConfig,
        rng: random.Random,
        canvas: Canvas,
        *,
        barcode_font_path: Path,
    ) -> None:
        """Store the data, layout, RNG, and drawing surface."""
        self._data = data
        self._layout = layout
        self._config = config
        self._rng = rng
        self._canvas = canvas
        self._barcode_font_path = barcode_font_path
        self._text_size = layout.text_size
        self._previous_section: Section | None = None

    def render(self) -> None:
        """Draw every selected section top-to-bottom, then crop the page."""
        for section in self._layout.sections:
            self._draw_section(section)
            self._previous_section = section
        self._canvas.crop_white_borders()

    def _draw_section(self, section: Section) -> None:
        """Dispatch one section to its drawing method."""
        match section:
            case Section.STORE:
                self._draw_store()
            case Section.DETAILS:
                self._draw_details()
            case Section.DOMAIN:
                self._draw_domain()
            case Section.RECEIPT_ID:
                self._draw_receipt_id()
            case Section.BRANCH:
                self._draw_branch()
            case Section.CHECKOUT:
                self._draw_checkout()
            case Section.DATE:
                self._draw_date()
            case Section.SEPARATOR:
                self._draw_separator()
            case Section.ITEMS:
                self._draw_items()
            case Section.SUMMARY:
                self._draw_summary()
            case Section.BARCODE:
                self._draw_barcode()

    @property
    def _legacy(self) -> bool:
        """Whether the legacy notebook template is active."""
        return self._layout.preset is LayoutPreset.LEGACY

    def _draw_store(self) -> None:
        """Draw the store name; the legacy template uses a large heading."""
        self._canvas.advance(10)
        preferred = self._layout.height // 20 if self._legacy else self._text_size
        font_size = self._canvas.fit_font_size(self._data.store, preferred)
        self._canvas.text(self._data.store, x_factor=2, font_size=font_size)

    def _draw_details(self) -> None:
        """Draw phone, fax, address, and email."""
        self._canvas.advance(5)
        self._canvas.advance(5)
        self._canvas.text(
            f"טל׳ {self._data.phone}",
            x_factor=2,
            font_size=self._text_size,
        )

        self._canvas.advance(5)
        self._canvas.text(
            f"פקס: {self._data.fax}",
            x_factor=2,
            font_size=self._text_size,
        )

        self._canvas.advance(5)
        self._canvas.text(self._data.address, x_factor=2, font_size=self._text_size)

        self._canvas.advance(5)
        self._canvas.text(self._data.email, x_factor=2, font_size=self._text_size)

    def _draw_domain(self) -> None:
        """Draw the store domain."""
        self._canvas.advance(5)
        self._canvas.text(self._data.domain, x_factor=2, font_size=self._text_size)

    def _draw_receipt_id(self) -> None:
        """Draw the receipt-number label and value."""
        self._canvas.advance(5)
        label = self._rng.choice(_RECEIPT_ID_LABELS)
        self._canvas.text(label, x_factor=1.28, font_size=self._text_size)
        self._canvas.text(
            self._data.receipt_id,
            x_factor=2,
            font_size=self._layout.height // 43,
        )

    def _draw_branch(self) -> None:
        """Draw the branch label and value."""
        self._canvas.advance(7)
        label = self._rng.choice(_BRANCH_LABELS)
        self._canvas.text(label, x_factor=1.28, font_size=self._text_size)
        self._canvas.text(
            self._data.branch,
            x_factor=2.5,
            font_size=self._layout.height // 50,
        )

    def _draw_checkout(self) -> None:
        """Draw the checkout label and value."""
        paired_with_receipt_id = self._legacy and self._previous_section is Section.RECEIPT_ID
        if not paired_with_receipt_id:
            self._canvas.advance(7)
        label = self._rng.choice(_CHECKOUT_LABELS)
        self._canvas.text(label, x_factor=4, font_size=self._text_size)
        self._canvas.text(
            self._data.checkout,
            x_factor=7,
            font_size=self._layout.height // 50,
        )

    def _draw_date(self) -> None:
        """Draw the receipt date."""
        self._canvas.advance(self._rng.randint(0, self._layout.height // 100))
        self._canvas.text(
            self._data.date,
            x_factor=self._rng.choice((100, 2, 1)),
            font_size=self._text_size,
        )

    def _draw_separator(self) -> None:
        """Draw the dashed-looking line above the item table."""
        self._canvas.advance(self._rng.randint(0, self._layout.height // 20))
        separator = " ".join(["-"] * (self._layout.height // 3))
        self._canvas.text(separator, x_factor=2, font_size=self._text_size)

    def _draw_items(self) -> None:
        """Draw the item table using the selected template's row style."""
        if self._legacy:
            self._draw_legacy_items()
        else:
            self._draw_classic_items()

    def _draw_classic_items(self) -> None:
        """Draw the original single-receipt table."""
        self._canvas.advance(self._rng.randint(0, self._layout.height // 10))
        self._draw_headers(_CLASSIC_COLUMNS)
        self._canvas.advance(self._rng.randint(0, self._layout.height // 20))
        row_gap = self._rng.randint(0, self._layout.height // 30)

        for item in self._data.items:
            self._canvas.text(item.name, x_factor=1.15, font_size=self._text_size)
            self._canvas.advance(row_gap)
            weighed_price = item.weighed_price if item.weighed_price is not None else 0.0
            self._canvas.text(
                f'X {weighed_price:.2f} לק"ג',
                x_factor=3,
                font_size=self._text_size,
            )
            self._canvas.text(
                f"{item.quantity:.3f}",
                x_factor=1.5,
                font_size=self._text_size,
            )
            self._canvas.text(
                f" ₪{item.total:.2f}",
                x_factor=10,
                font_size=self._text_size,
            )
            self._canvas.advance(row_gap)

    def _draw_legacy_items(self) -> None:
        """Draw the original dataset-style table with weighed and unit rows."""
        self._canvas.advance(self._rng.randint(0, self._layout.height // 30))
        self._draw_headers(_LEGACY_COLUMNS)
        self._canvas.advance(self._rng.randint(0, self._layout.height // 30))
        row_gap = self._rng.randint(0, self._layout.height // 80)

        for item in self._data.items:
            self._draw_legacy_item(item, row_gap)

    def _draw_headers(self, columns: tuple[str, ...]) -> None:
        """Draw column headings and their underlines."""
        for factor, column in zip(_COLUMN_FACTORS, columns, strict=True):
            self._canvas.text(column, x_factor=factor, font_size=14)
        self._canvas.advance(3)
        for factor, column in zip(_COLUMN_FACTORS, columns, strict=True):
            self._canvas.text((len(column) + 2) * "-", x_factor=factor, font_size=14)

    def _draw_legacy_item(self, item: LineItem, row_gap: int) -> None:
        """Draw one weighed or unit-priced product row."""
        if item.weighed:
            self._canvas.text(item.code, x_factor=1.15, font_size=self._text_size)
            self._canvas.text(item.name, x_factor=2.5, font_size=self._text_size)
            self._canvas.advance(row_gap)
            weighed_price = item.weighed_price if item.weighed_price is not None else 0.0
            self._canvas.text(
                f'X {weighed_price:.2f} לק"ג',
                x_factor=3,
                font_size=self._text_size,
            )
            self._canvas.text(
                f"{item.quantity:.3f}",
                x_factor=1.5,
                font_size=self._text_size,
            )
        else:
            self._canvas.text(item.code, x_factor=1.15, font_size=self._text_size)
            self._canvas.text(item.name, x_factor=3.3, font_size=self._text_size)
            self._canvas.text(
                f"{item.quantity:.0f}",
                x_factor=2.0,
                font_size=self._text_size,
            )

        self._canvas.text(
            f" ₪{item.total:.2f}",
            x_factor=10,
            font_size=self._text_size,
        )
        self._canvas.advance(row_gap)

    def _draw_summary(self) -> None:
        """Draw the pre-VAT subtotal and the final amount."""
        self._canvas.advance(self._rng.randint(0, self._layout.height // 40))
        self._canvas.text(
            "תשלום ללא מעמ                         " + f"{self._data.subtotal:.2f}",
            x_factor=2,
            font_size=self._text_size,
        )
        self._canvas.advance(self._rng.randint(0, self._layout.height // 40))
        self._canvas.text(
            "סהכ לתשלום                        " + f"{self._data.total:.2f}",
            x_factor=2,
            font_size=self._text_size,
        )

    def _draw_barcode(self) -> None:
        """Draw the barcode."""
        self._canvas.advance(5)
        self._canvas.barcode(
            self._data.barcode,
            width=self._config.barcode_width,
            font_path=self._barcode_font_path,
        )
