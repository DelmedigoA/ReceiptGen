"""Render a bilingual, cash-settled restaurant bill in Indonesian rupiah."""

from __future__ import annotations

import random
from datetime import datetime, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, ConfigDict, Field

from .canvas import Canvas
from .config import ReceiptConfig
from .identifiers import random_barcode
from .layout import Layout, Section

if TYPE_CHECKING:
    from .models import ReceiptData


class ClosedBillDetails(BaseModel):
    """Cash closeout and point-of-sale fields printed on a closed bill."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    guests: int = Field(ge=1)
    operator: str
    pos_title: str
    check_number: int = Field(ge=1)
    social_handle: str
    currency: Literal["IDR"] = "IDR"
    cash_tendered: float = Field(ge=0)
    change: float = Field(ge=0)
    closed_at: str


_MERCHANTS = ("Krepi Sari", "Batter & Bloom", "The Folded Pan")
_HEBREW_MERCHANTS = ("קרפי סארי", "בלילה ופרח", "המחבת המקופלת")
_STREETS = ("Jl. Kenanga", "Jl. Taman Sari", "Jl. Cendana")
_HEBREW_STREETS = ("רחוב קננגה", "רחוב תמן סארי", "רחוב צ׳נדנה")
_AREAS = ("Kemang", "Menteng", "Cikini")
_HEBREW_AREAS = ("קמאנג", "מנטנג", "צ׳יקיני")
_HANDLES = ("@krepisari.example", "@batterandbloom.example", "@foldedpan.example")
_OPERATORS = ("Rani", "Dewi", "Ayu", "Bima", "Dimas")
_ENGLISH_ITEMS = (
    ("Banana Crepe", "Chocolate Crepe", "Honey Crepe", "Cheese Crepe"),
    ("Iced Java Tea", "Mineral Water", "Ginger Tea", "Lime Soda"),
    ("Black Coffee", "Milk Coffee", "Pandan Cake", "Coconut Pancake"),
)
_HEBREW_ITEMS = (
    ("קרפ בננה", "קרפ שוקולד", "קרפ דבש", "קרפ גבינה"),
    ("תה ג׳אווה קר", "מים מינרליים", "תה ג׳ינג׳ר", "סודה ליים"),
    ("קפה שחור", "קפה עם חלב", "עוגת פנדן", "פנקייק קוקוס"),
)


def build_data(config: ReceiptConfig, *, seed: int) -> ReceiptData:
    """Build a fictional Indonesian restaurant transaction from named streams."""
    from .models import LineItem, ReceiptData

    identity_rng = random.Random(f"{seed}:closed-bill:identity")
    basket_rng = random.Random(f"{seed}:closed-bill:basket")
    transaction_rng = random.Random(f"{seed}:closed-bill:transaction")
    clock_rng = random.Random(f"{seed}:closed-bill:clock")
    hebrew = config.language == "hebrew"

    store_index = identity_rng.randrange(len(_MERCHANTS))
    store = (_HEBREW_MERCHANTS if hebrew else _MERCHANTS)[store_index]
    street = (_HEBREW_STREETS if hebrew else _STREETS)[store_index]
    area = (_HEBREW_AREAS if hebrew else _AREAS)[store_index]
    city = "ג׳קרטה" if hebrew else "Jakarta"
    address = f"{identity_rng.randrange(1, 99)} {street}\n{city}, {area}"
    phone = f"021 555 {identity_rng.randrange(1000, 9999):04d}"
    handle = _HANDLES[store_index]

    item_count = basket_rng.randint(config.min_items, config.max_items)
    item_names = _HEBREW_ITEMS if hebrew else _ENGLISH_ITEMS
    choices = [name for group in item_names for name in group]
    sampled = basket_rng.sample(choices, min(item_count, len(choices)))
    if item_count > len(sampled):
        sampled.extend(basket_rng.choices(choices, k=item_count - len(sampled)))

    items = []
    for index, name in enumerate(sampled):
        code_rng = random.Random(f"{seed}:closed-bill:line:{index}")
        quantity = basket_rng.choice((1, 1, 1, 2))
        unit_price = basket_rng.randrange(12, 96, 3) * 1000
        total = unit_price * quantity
        items.append(
            LineItem(
                code=f"{code_rng.randrange(10_000, 99_999)}{index:02d}",
                name=name,
                quantity=quantity,
                unit_price=float(unit_price),
                total=float(total),
                weighed=False,
            )
        )

    subtotal = sum(Decimal(str(item.total)) for item in items)
    total = subtotal
    rounded_total = int(total)
    tendered = ((rounded_total + 49_999) // 50_000) * 50_000
    if tendered == rounded_total:
        tendered += 50_000

    start = datetime(2026, 1, 1) + timedelta(
        days=clock_rng.randrange(365),
        hours=clock_rng.randrange(10, 23),
        minutes=clock_rng.randrange(60),
    )
    closed = start + timedelta(minutes=clock_rng.randint(8, 34), seconds=clock_rng.randrange(60))
    closed_stamp = closed.strftime("%d/%m/%Y %H:%M")
    date = start.strftime("%d/%m/%Y")
    time = start.strftime("%H:%M")
    details = ClosedBillDetails(
        guests=transaction_rng.randint(1, 4),
        operator=transaction_rng.choice(_OPERATORS),
        pos_title="קופאי/ת" if hebrew else "Cashier",
        check_number=transaction_rng.randint(1000, 9999),
        social_handle=handle,
        currency="IDR",
        cash_tendered=float(tendered),
        change=float(tendered - rounded_total),
        closed_at=closed_stamp,
    )

    return ReceiptData(
        store=store,
        date=date,
        time=time,
        receipt_id=f"A{transaction_rng.randrange(10**11, 10**12)}",
        branch="1",
        checkout="1",
        phone=phone,
        fax=phone,
        address=address,
        email=f"hello@{handle.removeprefix('@')}",
        domain=handle.removeprefix("@").removesuffix(".example") + ".example",
        items=tuple(items),
        subtotal=float(subtotal),
        vat_rate=0.0,
        vat=0.0,
        total=float(total),
        barcode=random_barcode(transaction_rng),
        payment_method="CASH" if not hebrew else "מזומן",
        closed_bill=details,
    )


class ClosedBillRenderer:
    """Typeset the market's broad wordmark, narrow rows, and large closeout."""

    def __init__(self, data: ReceiptData, layout: Layout, canvas: Canvas) -> None:
        """Store the receipt and derive type and spacing from its paper width."""
        if data.closed_bill is None:
            raise ValueError("a closed-bill layout needs closed-bill details")
        self._data = data
        self._bill = data.closed_bill
        self._layout = layout
        self._canvas = canvas
        self._width = layout.width
        self._margin = round(self._width * 0.065)
        self._rtl = canvas.direction == "rtl"
        self._body_size = max(10, min(layout.text_size, round(self._width * 0.037)))
        self._pitch = round(self._width * 0.044)
        self._money_size = max(self._body_size, round(self._width * 0.053))

    def render(self) -> None:
        """Draw configured sections in order and pad the finished paper."""
        handlers = {
            Section.STORE: self._store,
            Section.DETAILS: self._details,
            Section.ITEMS: self._items,
            Section.SUMMARY: self._summary,
            Section.PAYMENT: self._payment,
            Section.FOOTER: self._footer,
        }
        for section in self._layout.sections:
            handler = handlers.get(section)
            if handler is not None:
                handler()
        self._canvas.crop_white_borders()
        self._canvas.pad_top(round(self._width * 0.035))
        self._canvas.pad_bottom(round(self._width * 0.035))

    def _size(self, text: str, preferred: int, available: int | None = None) -> int:
        return self._canvas.fit_font_size(
            text,
            preferred,
            max_width=available or self._width - self._margin * 2,
        )

    def _center(
        self,
        text: str,
        *,
        size: int | None = None,
        bold: bool = False,
        direction: str | None = None,
    ) -> None:
        preferred = size or self._body_size
        font_size = self._size(text, preferred)
        if direction == "ltr":
            font = self._canvas._font(font_size)
            scale = self._canvas._horizontal_scale
            width = font.getlength(text) * scale
            x = round((self._width - width) / 2)
            self._canvas.text_at(text, x=x, font_size=font_size, direction="ltr", bold=bold)
        else:
            self._canvas.text(text, x_factor=2, font_size=font_size, bold=bold)
        self._canvas.advance(max(0, self._pitch - self._canvas._line_height))

    def _left(self, text: str, *, size: int | None = None, bold: bool = False) -> None:
        preferred = size or self._body_size
        self._canvas.text_at(
            text,
            x=self._margin,
            font_size=self._size(text, preferred, self._width - self._margin * 2),
            direction="ltr" if self._rtl else None,
            bold=bold,
        )
        self._canvas.advance(max(0, self._pitch - self._canvas._line_height))

    def _right(
        self,
        text: str,
        *,
        size: int | None = None,
        bold: bool = False,
        direction: str | None = None,
    ) -> None:
        preferred = size or self._body_size
        font_size = self._size(text, preferred, self._width - self._margin * 2)
        if direction is None:
            self._canvas.text_right(
                text,
                font_size=font_size,
                pad=self._margin,
                bold=bold,
            )
        else:
            font = self._canvas._font(font_size)
            scale = self._canvas._horizontal_scale
            x = round(self._width - font.getlength(text) * scale - self._margin)
            self._canvas.text_at(
                text,
                x=max(0, x),
                font_size=font_size,
                direction=direction,
                bold=bold,
            )
        self._canvas.advance(max(0, self._pitch - self._canvas._line_height))

    def _rule(self, *, double: bool = False) -> None:
        self._canvas.rule(font_size=max(12, round(self._body_size * 0.78)), pad=self._margin)
        self._canvas.advance(round(self._pitch * 0.45))
        if double:
            self._canvas.rule(font_size=max(12, round(self._body_size * 0.78)), pad=self._margin)
            self._canvas.advance(round(self._pitch * 0.25))

    def _pair(
        self,
        left: str,
        right: str,
        *,
        left_direction: str | None = None,
        right_direction: str | None = None,
        size: int | None = None,
        bold: bool = False,
    ) -> None:
        """Draw two concise fields on one line with independent column widths."""
        column_width = round((self._width - self._margin * 2) * 0.47)
        preferred_size = size or self._body_size
        left_size = self._size(left, preferred_size, column_width)
        right_size = self._size(right, preferred_size, column_width)
        left_direction = left_direction or ("rtl" if self._rtl else None)
        self._canvas.text_at(
            left,
            x=self._margin,
            font_size=left_size,
            direction=left_direction,
            bold=bold,
        )
        font = self._canvas._font(right_size)
        x = round(
            self._width - font.getlength(right) * self._canvas._horizontal_scale - self._margin
        )
        self._canvas.text_at(
            right,
            x=max(0, x),
            font_size=right_size,
            direction=right_direction or left_direction,
            bold=bold,
        )
        self._canvas.advance(max(0, self._pitch - self._canvas._line_height))

    def _amount(
        self,
        label: str,
        value: int,
        *,
        size: int | None = None,
        bold: bool = False,
    ) -> None:
        amount = f"{value:,}"
        if self._rtl:
            self._pair(
                amount,
                label,
                left_direction="ltr",
                right_direction="rtl",
                size=size,
                bold=bold,
            )
        else:
            self._pair(label, amount, right_direction="ltr", size=size, bold=bold)

    def _store(self) -> None:
        name = self._data.store.upper()
        category = "קרפריה" if self._rtl else "C R E P E R I E"
        self._center(name, size=round(self._width * 0.075), bold=True)
        self._center(
            category,
            size=round(self._width * 0.034),
            direction="ltr" if not self._rtl else None,
        )
        self._canvas.advance(round(self._pitch * 0.45))
        for line in self._data.address.splitlines():
            self._center(line)
        self._center(self._data.phone, direction="ltr")
        self._center(self._bill.social_handle, size=round(self._body_size * 0.88), direction="ltr")
        check_label = "חשבון" if self._rtl else "Check"
        self._center(f"{check_label}: {self._bill.check_number}")
        self._canvas.advance(round(self._pitch * 0.12))

    def _details(self) -> None:
        if self._rtl:
            self._pair(
                f"סועדים: {self._bill.guests}",
                f"מפעיל: {self._bill.operator}",
                right_direction="rtl",
            )
            self._right(f"תפקיד: {self._bill.pos_title}")
            self._pair(
                f"קבלה: {self._data.receipt_id}",
                f"{self._data.date} {self._data.time}",
                right_direction="ltr",
            )
        else:
            self._pair(f"Pax: {self._bill.guests}", f"OP: {self._bill.operator}")
            self._left(f"POS Title: {self._bill.pos_title}")
            self._pair(
                f"Rcpt#: {self._data.receipt_id}",
                f"{self._data.date} {self._data.time}",
                right_direction="ltr",
            )
        self._rule()

    def _items(self) -> None:
        for item in self._data.items:
            label = f"{item.quantity:g} {item.name}"
            amount = f"{int(item.total):,}"
            if self._rtl:
                self._pair(
                    amount,
                    label,
                    left_direction="ltr",
                    right_direction="rtl",
                )
            else:
                self._pair(label, amount, right_direction="ltr")
        self._rule()

    def _summary(self) -> None:
        subtotal = round(self._data.subtotal)
        total = round(self._data.total)
        subtotal_label = "סכום ביניים:" if self._rtl else "SUBTOTAL:"
        total_label = "סה״כ:" if self._rtl else "TOTAL"
        self._amount(subtotal_label, subtotal, size=self._money_size)
        self._rule()
        self._amount(total_label, total, size=round(self._width * 0.067), bold=True)

    def _payment(self) -> None:
        cash_label = "מזומן:" if self._rtl else "CASH"
        change_label = "עודף:" if self._rtl else "Change"
        self._amount(cash_label, round(self._bill.cash_tendered), size=self._money_size)
        self._amount(change_label, round(self._bill.change), size=self._money_size)
        self._rule(double=True)

    def _footer(self) -> None:
        closed = "חשבון סגור" if self._rtl else "Closed Bill"
        thanks = "תודה שביקרתם במטבח שלנו" if self._rtl else "Thank you for visiting our kitchen"
        self._center(closed, size=round(self._width * 0.052))
        self._center(
            f"<  {self._bill.closed_at}  >",
            size=round(self._body_size * 0.95),
            direction="ltr",
        )
        self._center(thanks, size=self._body_size)
        self._center(self._data.store, size=self._body_size, bold=True)
