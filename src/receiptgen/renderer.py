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
from .fast_food_art import pickup_number_mask
from .layout import FAST_FOOD_SECTIONS, Layout, LayoutPreset, Section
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
_FAST_FOOD_SECTION_POSITIONS: Final[dict[Section, float]] = {
    Section.ORDER_NUMBER: 0.38,
    Section.FOOTER: 2.14,
    Section.SEPARATOR: 2.30,
}
_HEBREW_PAYMENT_LABELS: Final[dict[str, str]] = {
    "CASH": "מזומן",
    "VISA": "ויזה",
    "MASTERCARD": "מאסטרקארד",
    "AMEX": "אמריקן אקספרס",
    "DEBIT": "חיוב",
}
_HEBREW_AMOUNT_INSET: Final[float] = 0.10
_FAST_FOOD_AMOUNT_INSET: Final[float] = 0.05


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
        variation_seed: int | None = None,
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
        seed_key = repr(rng.getstate()) if variation_seed is None else str(variation_seed)
        self._column_shift = 0
        self._pickup_spacing = 0
        if "columns" in config.fast_food.variations:
            column_rng = random.Random(f"{seed_key}:columns")
            self._column_shift = round(column_rng.uniform(-0.012, 0.012) * layout.width)
        if "pickup-spacing" in config.fast_food.variations:
            pickup_rng = random.Random(f"{seed_key}:pickup-spacing")
            self._pickup_spacing = round(pickup_rng.uniform(-0.008, 0.008) * layout.width)

    def render(self) -> None:
        """Draw every selected section top-to-bottom, then crop the page."""
        reference_order = self._fast_food and self._layout.sections == FAST_FOOD_SECTIONS
        fit_paper = "length" in self._config.fast_food.variations
        for section in self._layout.sections:
            use_reference_position = not fit_paper or section is Section.ORDER_NUMBER
            if (
                reference_order
                and use_reference_position
                and section in _FAST_FOOD_SECTION_POSITIONS
            ):
                position = round(self._layout.width * _FAST_FOOD_SECTION_POSITIONS[section])
                self._canvas.y = max(self._canvas.y, position)
            self._draw_section(section)
            self._previous_section = section
        self._canvas.crop_white_borders()
        if self._fast_food:
            width = self._layout.width
            if Section.STORE in self._layout.sections:
                self._canvas.pad_top(round(width * 0.345))
            bottom = width // 13
            if not fit_paper:
                bottom = max(bottom, round(width * 2.82) - self._canvas.image.height)
            self._canvas.pad_bottom(bottom)
        elif self._english:
            margin = max(6, self._layout.width // 40)
            self._canvas.pad_top(margin)
            self._canvas.pad_bottom(margin)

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
            case Section.PAYMENT:
                self._draw_payment()
            case Section.FOOTER:
                self._draw_footer()
            case Section.BARCODE:
                self._draw_barcode()
            case Section.ORDER_NUMBER:
                self._draw_order_number()

    @property
    def _legacy(self) -> bool:
        """Whether the legacy notebook template is active."""
        return self._layout.preset is LayoutPreset.LEGACY

    @property
    def _english(self) -> bool:
        """Whether the preset uses English-language rendering."""
        return self._layout.preset in (LayoutPreset.THERMAL, LayoutPreset.FAST_FOOD)

    @property
    def _fast_food(self) -> bool:
        """Whether the fast-food order receipt template is active."""
        return self._layout.preset in (
            LayoutPreset.FAST_FOOD,
            LayoutPreset.FAST_FOOD_HEBREW,
        )

    @property
    def _hebrew_fast_food(self) -> bool:
        """Whether the fast-food receipt uses RTL Hebrew content."""
        return self._layout.preset is LayoutPreset.FAST_FOOD_HEBREW

    @property
    def _margin(self) -> int:
        """Horizontal paper margin used by the English templates."""
        return max(4, int(self._layout.width * 0.045))

    @property
    def _content_width(self) -> int:
        """Printable width inside the paper margins."""
        return max(1, self._layout.width - self._margin - self._right_margin)

    @property
    def _right_margin(self) -> int:
        """Leave room beside fast-food text for the yellow edge legend."""
        return round(self._layout.width * 0.115) if self._fast_food else self._margin

    @property
    def _amount_inset(self) -> int:
        """Additional gap that keeps totals clear of the edge legend."""
        if self._hebrew_fast_food:
            return round(self._layout.width * _HEBREW_AMOUNT_INSET)
        if self._fast_food:
            return round(self._layout.width * _FAST_FOOD_AMOUNT_INSET)
        return 0

    def _draw_store(self) -> None:
        """Draw the store name; each template has its own heading style."""
        self._canvas.advance(10)
        if self._fast_food:
            self._canvas.horizontal_rule(pad=self._margin, right_pad=self._right_margin)
            self._canvas.advance(4)
            store = self._data.store if self._hebrew_fast_food else self._data.store.title()
            self._draw_fast_food_header_line(store)
            return
        if self._english:
            text = self._data.store.upper()
            font_size = self._canvas.fit_font_size(
                text,
                self._layout.height // 24,
                max_width=self._content_width,
            )
        else:
            text = self._data.store
            preferred = self._layout.height // 20 if self._legacy else self._text_size
            font_size = self._canvas.fit_font_size(text, preferred)
        self._canvas.text(text, x_factor=2, font_size=font_size)

    def _draw_details(self) -> None:
        """Draw merchant contact details in the template's style."""
        if self._fast_food:
            for line in self._data.address.splitlines():
                self._canvas.advance(2)
                self._draw_fast_food_header_line(line)
            self._canvas.advance(2)
            if self._hebrew_fast_food:
                self._draw_fast_food_header_line(
                    f"סניף {self._data.branch}   טל׳ {self._data.phone}"
                )
                self._canvas.advance(self._layout.width // 35)
                self._draw_fast_food_header_line("ברוכים הבאים")
                self._canvas.advance(2)
                self._draw_fast_food_header_line("איסוף עצמי מהדלפק")
                return
            self._draw_fast_food_header_line(
                f"Store #{self._data.branch}   Tel: {self._data.phone}"
            )
            self._canvas.advance(self._layout.width // 35)
            self._draw_fast_food_header_line("Welcome to our counter")
            self._canvas.advance(2)
            self._draw_fast_food_header_line(f"@ {self._data.store.title()}")
            return
        if self._english:
            self._canvas.advance(4)
            address_size = self._canvas.fit_font_size(
                self._data.address,
                self._text_size,
                max_width=self._content_width,
            )
            self._canvas.text(self._data.address, x_factor=2, font_size=address_size)
            self._canvas.advance(2)
            self._canvas.text(f"Tel: {self._data.phone}", x_factor=2, font_size=self._text_size)
            return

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

    def _draw_fast_food_header_line(self, line: str) -> None:
        """Center one receipt header line inside the printable column."""
        font_size = self._canvas.fit_font_size(line, self._text_size, max_width=self._content_width)
        self._canvas.text(
            line,
            x_factor=2,
            font_size=font_size,
            x_offset=(self._margin - self._right_margin) // 2,
        )

    def _draw_domain(self) -> None:
        """Draw the store domain."""
        self._canvas.advance(5)
        self._canvas.text(self._data.domain, x_factor=2, font_size=self._text_size)

    def _draw_receipt_id(self) -> None:
        """Draw the receipt-number label and value."""
        if self._fast_food:
            self._canvas.advance(4)
            label = (
                f"מכירה {self._data.receipt_id}"
                if self._hebrew_fast_food
                else f"SALE #{self._data.receipt_id}"
            )
            self._canvas.text(
                label,
                x_factor=2,
                font_size=self._text_size,
            )
            return
        if self._english:
            self._canvas.advance(4)
            self._canvas.text_at(
                f"Trans # {self._data.receipt_id}",
                x=self._margin,
                font_size=self._text_size,
            )
            return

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
        if self._english:
            self._canvas.advance(2)
            self._canvas.text_at(
                f"Store #{self._data.branch}",
                x=self._margin,
                font_size=self._text_size,
            )
            return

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
        if self._english:
            self._canvas.advance(2)
            self._canvas.text_at(
                f"Register {self._data.checkout}",
                x=self._margin,
                font_size=self._text_size,
            )
            return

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
        """Draw the receipt date, and the time beside it on thermal receipts."""
        if self._fast_food:
            self._canvas.advance(self._layout.width // 8)
            register = (
                f"קיוסק {self._data.checkout}"
                if self._hebrew_fast_food
                else f"KIOSK {self._data.checkout}"
            )
            timestamp = f"{self._data.date} {self._data.time}"
            register_size = self._canvas.fit_font_size(
                register, self._text_size, max_width=self._content_width // 3
            )
            timestamp_size = self._canvas.fit_font_size(
                timestamp, self._text_size, max_width=self._content_width * 2 // 3
            )
            if self._hebrew_fast_food:
                self._canvas.text_right(register, font_size=register_size, pad=self._right_margin)
                self._canvas.text_at(
                    timestamp,
                    x=self._margin + self._amount_inset,
                    font_size=timestamp_size,
                    direction="ltr",
                )
            else:
                self._canvas.text_right(
                    timestamp,
                    font_size=timestamp_size,
                    pad=self._right_margin + self._amount_inset,
                )
                self._canvas.text_at(register, x=self._margin, font_size=register_size)
            return
        if self._english:
            self._canvas.advance(4)
            self._canvas.text_at(self._data.date, x=self._margin, font_size=self._text_size)
            self._canvas.text_right(
                self._data.time,
                font_size=self._text_size,
                pad=self._margin,
            )
            self._canvas.advance(2)
            return

        self._canvas.advance(self._rng.randint(0, self._layout.height // 100))
        self._canvas.text(
            self._data.date,
            x_factor=self._rng.choice((100, 2, 1)),
            font_size=self._text_size,
        )

    def _draw_separator(self, *, pickup_gap: int = 0) -> None:
        """Draw a rule between receipt sections."""
        if self._fast_food:
            self._canvas.advance(4)
            self._canvas.horizontal_rule(pad=self._margin, right_pad=self._right_margin)
            self._canvas.advance(max(0, self._layout.width // 26 + pickup_gap))
            return
        if self._english:
            self._canvas.advance(4)
            self._canvas.rule(font_size=self._text_size, pad=self._margin)
            self._canvas.advance(4)
            return

        self._canvas.advance(self._rng.randint(0, self._layout.height // 20))
        separator = " ".join(["-"] * (self._layout.height // 3))
        self._canvas.text(separator, x_factor=2, font_size=self._text_size)

    def _draw_items(self) -> None:
        """Draw the item table using the selected template's row style."""
        if self._fast_food:
            self._draw_fast_food_items()
        elif self._english:
            self._draw_thermal_items()
        elif self._legacy:
            self._draw_legacy_items()
        else:
            self._draw_classic_items()

    def _draw_order_number(self) -> None:
        """Set the customer-facing pickup number apart from the sale ID."""
        if self._data.order_number is None:
            return
        self._draw_separator(pickup_gap=self._pickup_spacing)
        self._canvas.center_mask(
            pickup_number_mask(self._data.order_number, height=round(self._layout.width * 0.244))
        )

    def _draw_fast_food_items(self) -> None:
        """Print quantity, item and price columns with indented menu modifiers."""
        self._canvas.advance(self._layout.width // 17)
        columns = ("כמות", "פריט", "סכום") if self._hebrew_fast_food else ("QTY", "ITEM", "TOTAL")
        self._draw_fast_food_row(*columns, heading=True)
        for item in self._data.items:
            self._draw_fast_food_row(f"{item.quantity:.0f}", item.name, f"{item.total:.2f}")
            for modifier in item.modifiers:
                amount = "" if modifier.total is None else f"{modifier.total:.2f}"
                self._draw_fast_food_row(
                    f"{item.quantity:.0f}", modifier.name, amount, modifier=True
                )

    def _draw_fast_food_row(
        self,
        quantity: str,
        name: str,
        amount: str,
        *,
        heading: bool = False,
        modifier: bool = False,
    ) -> None:
        """Place a row inside three non-overlapping column widths."""
        if self._hebrew_fast_food:
            self._draw_hebrew_fast_food_row(
                quantity, name, amount, heading=heading, modifier=modifier
            )
            return
        width = self._layout.width
        quantity_x = round(width * (0.075 if heading else 0.110))
        name_x = round(width * 0.156) + self._column_shift
        total_right = width - self._right_margin - self._amount_inset
        total_width = round(width * 0.18)
        gap = round(width * 0.012)
        if modifier:
            inset = round(width * 0.032)
            quantity_x += inset
            name_x += inset
        amount_pad = self._right_margin + self._amount_inset
        for text, x, width in (
            (quantity, quantity_x, name_x - quantity_x - gap),
            (name, name_x, total_right - total_width - name_x - gap),
            (amount, None, total_width),
        ):
            if text:
                size = self._canvas.fit_font_size(text, self._text_size, max_width=width)
                if x is None:
                    self._canvas.text_right(text, font_size=size, pad=amount_pad)
                else:
                    self._canvas.text_at(text, x=x, font_size=size)
        self._canvas.advance(5)

    def _draw_hebrew_fast_food_row(
        self,
        quantity: str,
        name: str,
        amount: str,
        *,
        heading: bool = False,
        modifier: bool = False,
    ) -> None:
        """Mirror the three columns so Hebrew reads from right to left."""
        width = self._layout.width
        content_left = self._margin
        content_right = width - self._right_margin
        amount_left = content_left + self._amount_inset
        amount_width = round(width * 0.18)
        quantity_width = round(width * 0.12 if heading else width * 0.10)
        gap = round(width * 0.012)
        quantity_right = content_right
        name_right = content_right - quantity_width - gap - self._column_shift
        if modifier:
            inset = round(width * 0.032)
            quantity_right -= inset
            name_right -= inset
        name_left = amount_left + amount_width + gap - self._column_shift
        name_width = max(1, name_right - name_left)
        for text, kind in ((quantity, "quantity"), (name, "name"), (amount, "amount")):
            if not text:
                continue
            max_width = {
                "quantity": quantity_width,
                "name": name_width,
                "amount": amount_width,
            }[kind]
            size = self._canvas.fit_font_size(text, self._text_size, max_width=max_width)
            if kind == "quantity":
                self._canvas.text_right(text, font_size=size, pad=width - quantity_right)
            elif kind == "name":
                self._canvas.text_right(text, font_size=size, pad=width - name_right)
            else:
                self._canvas.text_at(text, x=amount_left, font_size=size)
        self._canvas.advance(5)

    def _draw_thermal_items(self) -> None:
        """Draw name/price rows with quantity details underneath.

        The US thermal style keeps the item name on the left and the row total
        on the right. A multiplier line sits under the item, matching how
        supermarket printers render ``2 @ 3.49``.
        """
        self._canvas.advance(4)
        for item in self._data.items:
            self._canvas.text_at(item.name, x=self._margin, font_size=self._text_size)
            self._canvas.text_right(
                f"${item.total:.2f}",
                font_size=self._text_size,
                pad=self._margin,
            )
            self._canvas.advance(2)

            if item.weighed:
                detail = f"{item.quantity:.2f} lb @ ${item.unit_price:.2f}/lb"
            elif item.quantity != 1:
                detail = f"{item.quantity:.0f} @ ${item.unit_price:.2f}"
            else:
                detail = ""

            if detail:
                self._canvas.text_at(
                    detail,
                    x=self._margin + 8,
                    font_size=self._text_size,
                )
                self._canvas.advance(1)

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
        """Draw the pre-tax subtotal and the final amount."""
        if self._hebrew_fast_food:
            self._canvas.advance(12)
            self._draw_amount_row("סכום ביניים", self._data.subtotal)
            self._draw_amount_row(
                f"מע״מ {self._data.vat_rate * 100:.2f}%",
                self._data.vat,
            )
            self._canvas.advance(2)
            self._draw_amount_row("סה״כ לתשלום", self._data.total)
            return
        if self._english:
            self._canvas.advance(12 if self._fast_food else 4)
            self._draw_amount_row("SUBTOTAL", self._data.subtotal)
            self._draw_amount_row(
                f"TAX {self._data.vat_rate * 100:.2f}%",
                self._data.vat,
            )
            self._canvas.advance(2)
            total_label = "TAKE-OUT TOTAL" if self._fast_food else "TOTAL"
            self._draw_amount_row(total_label, self._data.total)
            return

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

    def _draw_amount_row(self, label: str, amount: float) -> None:
        """Draw a label and an amount on opposite sides of the paper."""
        if self._hebrew_fast_food:
            self._canvas.text_right(label, font_size=self._text_size, pad=self._right_margin)
            self._canvas.text_at(
                f"₪{amount:.2f}",
                x=self._margin + self._amount_inset,
                font_size=self._text_size,
            )
            self._canvas.advance(2)
            return
        self._canvas.text_at(label, x=self._margin, font_size=self._text_size)
        formatted = f"{amount:.2f}" if self._fast_food else f"${amount:.2f}"
        self._canvas.text_right(
            formatted,
            font_size=self._text_size,
            pad=self._right_margin + self._amount_inset,
        )
        self._canvas.advance(2)

    def _draw_payment(self) -> None:
        """Draw the tender and the amount charged."""
        self._canvas.advance(4)
        method = self._data.payment_method
        if self._hebrew_fast_food:
            tender = _HEBREW_PAYMENT_LABELS.get(method or "", method or "")
            if method != "CASH":
                tender = f"אשראי - {tender}" if tender else "אשראי"
            self._draw_amount_row(tender, self._data.total)
            self._draw_amount_row("עודף", 0.0)
            return
        if self._fast_food and method != "CASH":
            method = f"CARD SALE - {method}"
        self._draw_amount_row(method, self._data.total)
        if self._fast_food:
            self._draw_amount_row("CHANGE", 0.0)

    def _draw_footer(self) -> None:
        """Draw the closing thank-you lines."""
        self._canvas.advance(8)
        if self._fast_food:
            label = (
                f"אסמכתא {self._data.branch}-{self._data.checkout}"
                if self._hebrew_fast_food
                else f"STORE REF #{self._data.branch}-{self._data.checkout}"
            )
            self._canvas.text(
                label,
                x_factor=2,
                font_size=self._text_size,
            )
            return
        self._canvas.text("THANK YOU!", x_factor=2, font_size=self._text_size)
        self._canvas.advance(2)
        self._canvas.text("PLEASE COME AGAIN", x_factor=2, font_size=self._text_size)

    def _draw_barcode(self) -> None:
        """Draw the barcode."""
        self._canvas.advance(5)
        self._canvas.barcode(
            self._data.barcode,
            width=min(self._config.barcode_width, self._content_width),
            font_path=self._barcode_font_path,
        )
