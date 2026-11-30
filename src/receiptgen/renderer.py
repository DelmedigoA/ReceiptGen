"""Compose a receipt from its data.

The renderer owns visual decisions only: font sizes, spacing, alignment, and
copy. All values come from :class:`~receiptgen.models.ReceiptData`, which keeps
layout deterministic and makes the sections easy to rearrange independently.
"""

from __future__ import annotations

from .canvas import Canvas
from .config import ReceiptConfig
from .models import LineItem, ReceiptData

# Section copy is defined once so a future language pack can replace it.
_LABEL_ITEM = "תאור המוצר"
_LABEL_AMOUNT = "סכום"
_LABEL_SUBTOTAL = "סה״כ פריטים"
_LABEL_THANKS = "תודה שקניתם אצלנו!"


class Renderer:
    """Draw a :class:`ReceiptData` onto a :class:`Canvas`."""

    def __init__(self, canvas: Canvas, config: ReceiptConfig) -> None:
        self.canvas = canvas
        self.config = config
        self.base = config.base_font_size

    def render(self, data: ReceiptData) -> None:
        """Draw every section, top to bottom."""
        self._store_header(data)
        self._store_details(data)
        self.canvas.rule(dashed=True)
        self._metadata(data)
        self.canvas.rule(dashed=True)
        self._items(data)
        self.canvas.rule()
        self._totals(data)
        self._payment(data)
        self.canvas.newline(self.base // 2)
        self.canvas.barcode(data.barcode)
        self._footer()

    # ------------------------------------------------------------------ sections

    def _store_header(self, data: ReceiptData) -> None:
        self.canvas.text(
            data.store,
            size=round(self.base * 2.0),
            x=self.canvas.width // 2,
            anchor="ma",
            spacing=0.4,
        )

    def _store_details(self, data: ReceiptData) -> None:
        small = self._small()
        for line in (
            data.address,
            f"טל׳ {data.phone}",
            f"פקס: {data.fax}",
            data.email,
            data.domain,
        ):
            self.canvas.text(line, size=small)

    def _metadata(self, data: ReceiptData) -> None:
        self.canvas.text(f"תאריך: {data.date}", size=self.base)
        self.canvas.text(f"קבלה מס׳ {data.receipt_id}", size=self.base)
        self.canvas.text(f"סניף: {data.branch}     קופה: {data.checkout}", size=self.base)

    def _items(self, data: ReceiptData) -> None:
        small = self._small()
        row_top = self.canvas.y
        self.canvas.text(_LABEL_ITEM, size=small, x=self.canvas.right, y=row_top)
        self.canvas.text(
            f"{_LABEL_AMOUNT} ({data.currency})",
            size=small,
            x=self.canvas.left,
            y=row_top,
            anchor="la",
        )
        self.canvas.y = row_top + self.canvas.advance_for(small)
        self.canvas.rule(gap=max(2, self.base // 6))

        for item in data.items:
            self._item(item)

    def _item(self, item: LineItem) -> None:
        """One product: name and money on the first line, details beneath."""
        row_top = self.canvas.y
        self.canvas.text(item.name, size=self.base, x=self.canvas.right, y=row_top)
        self.canvas.text(
            self._money(item.total),
            size=self.base,
            x=self.canvas.left,
            y=row_top,
            anchor="la",
        )
        self.canvas.y = row_top + self.canvas.advance_for(self.base)

        if item.weighed:
            detail = (
                f"קוד {item.code}   {item.quantity:.3f} ק״ג   {self._money(item.unit_price)} לק״ג"
            )
        else:
            detail = (
                f"קוד {item.code}   {item.quantity:.0f} יח׳   {self._money(item.unit_price)} ליח׳"
            )
        self.canvas.text(detail, size=self._small(), spacing=0.5)
        # A little air after each product so multi-line rows stay readable.
        self.canvas.newline(max(2, self.base // 6))

    def _totals(self, data: ReceiptData) -> None:
        self._amount_row(_LABEL_SUBTOTAL, data.subtotal, size=self.base)
        self._amount_row(f"מע״מ ({data.vat_rate:.0%})", data.vat, size=self.base)
        self.canvas.rule(gap=max(3, self.base // 4))
        self._amount_row("סה״כ לתשלום", data.total, size=round(self.base * 1.15))

    def _payment(self, data: ReceiptData) -> None:
        line = f"שולם ב{data.payment_method}"
        if data.card_last4:
            line = f"{line}  **** {data.card_last4}"
        self.canvas.text(line, size=self._small(), spacing=0.5)

    def _footer(self) -> None:
        self.canvas.text(
            _LABEL_THANKS,
            size=self._small(),
            x=self.canvas.width // 2,
            anchor="ma",
        )

    # ------------------------------------------------------------------- helpers

    def _amount_row(self, label: str, amount: float, *, size: int) -> None:
        row_top = self.canvas.y
        self.canvas.text(label, size=size, x=self.canvas.right, y=row_top)
        self.canvas.text(
            self._money(amount),
            size=size,
            x=self.canvas.left,
            y=row_top,
            anchor="la",
        )
        self.canvas.y = row_top + self.canvas.advance_for(size)

    def _small(self) -> int:
        """Size for secondary text."""
        return max(7, round(self.base * 0.85))

    @staticmethod
    def _money(value: float) -> str:
        """Format an amount with two decimals, avoiding ``-0.00``."""
        if abs(value) < 0.005:
            value = 0.0
        return f"{value:.2f}"
