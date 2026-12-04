"""Generate and typeset a fictional big-box gift-card checkout."""

from __future__ import annotations

import random
from decimal import ROUND_HALF_UP, Decimal
from itertools import pairwise

from PIL import Image, ImageDraw, ImageFont

from ..config import ReceiptConfig
from ..data.identifiers import random_time, random_us_date
from ..layout import Layout, Section
from ..models import BigBoxCheckout, LineItem, ReceiptData
from ..rendering.barcode import code128_mask
from ..rendering.canvas import Canvas

_BRANCHES = (
    ("0142", "820 Market Ridge Way\nBrookmere, OH 43000", "(614) 555-0142"),
    ("0281", "155 Valley Crossing\nPine Hollow, NC 27000", "(336) 555-0181"),
    ("0327", "421 Orchard Circle\nOakcrest, TX 75000", "(469) 555-0127"),
)
_GIFT_VALUES = (2000, 2500, 3000, 5000, 7500, 10000)
_PRODUCTS = (
    ("PAPER TOWEL", 329),
    ("DISH SOAP", 278),
    ("TRAIL MIX", 498),
    ("LED BULB", 647),
    ("HAND TOWEL", 588),
    ("NOTEBOOK", 179),
    ("SOAP BAR", 149),
    ("BATTERIES", 742),
)
_GIFT_CARD_CODE = "990000000000"


def build_big_box_data(config: ReceiptConfig, seed: int) -> ReceiptData:
    """Build a cash purchase and reconcile its activation, tax, and tender."""
    identity = random.Random(f"{seed}:big-box:identity")
    branch, address, phone = identity.choice(_BRANCHES)

    basket = random.Random(f"{seed}:big-box:basket")
    item_count = basket.randint(config.min_items, config.max_items)
    activation = random.Random(f"{seed}:big-box:activation")
    gift_cents = activation.choice(_GIFT_VALUES)
    products = basket.choices(range(len(_PRODUCTS)), k=item_count - 1)
    items = [
        LineItem(
            code=_GIFT_CARD_CODE,
            name="GIFT CARD",
            quantity=1,
            unit_price=gift_cents / 100,
            total=gift_cents / 100,
            weighed=False,
        )
    ]
    merchandise_cents = 0
    for index in products:
        name, cents = _PRODUCTS[index]
        merchandise_cents += cents
        items.append(
            LineItem(
                code=f"990000000{index + 1:03d}",
                name=name,
                quantity=1,
                unit_price=cents / 100,
                total=cents / 100,
                weighed=False,
            )
        )

    subtotal_cents = gift_cents + merchandise_cents
    unrounded_tax = merchandise_cents * Decimal(str(config.vat_rate))
    tax_cents = int(unrounded_tax.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    total_cents = subtotal_cents + tax_cents
    cash_cents = ((total_cents + 999) // 1000) * 1000

    register = random.Random(f"{seed}:big-box:register")
    receipt_id = f"{register.randrange(100_000_000):08d}"
    checkout = f"{register.randint(1, 20):02d}"
    operator = f"{register.randrange(100_000):05d}"
    date = random_us_date(register)
    time = f"{random_time(register)}:{register.randrange(60):02d}"
    return ReceiptData(
        store="Market Ridge",
        date=date,
        receipt_id=receipt_id,
        branch=branch,
        checkout=checkout,
        phone=phone,
        fax="",
        address=address,
        email="",
        domain="marketridge.example",
        items=tuple(items),
        subtotal=subtotal_cents / 100,
        vat_rate=config.vat_rate,
        vat=tax_cents / 100,
        total=total_cents / 100,
        barcode=f"{branch}{checkout}{receipt_id}",
        time=time,
        payment_method="CASH",
        big_box=BigBoxCheckout(
            lane_operator=operator,
            cash_tendered=cash_cents / 100,
            change=(cash_cents - total_cents) / 100,
            account_last_four=f"{activation.randrange(10_000):04d}",
            approval_code=f"TEST{activation.randrange(100):02d}",
            activation_reference=f"DEMO{activation.randrange(10_000):04d}",
            activation_amount=gift_cents / 100,
            ending_balance=gift_cents / 100,
        ),
    )


class BigBoxRenderer:
    """Print the sales slip and its attached gift-card activation record."""

    def __init__(
        self,
        data: ReceiptData,
        layout: Layout,
        canvas: Canvas,
        *,
        barcode_width: int,
    ) -> None:
        """Calculate a fixed set of print columns from the paper width."""
        if data.big_box is None:
            raise ValueError("a big-box receipt needs activation data")
        self._data = data
        self._checkout = data.big_box
        self._layout = layout
        self._canvas = canvas
        self._width = layout.width
        self._pad = round(self._width * 0.05)
        self._size = layout.text_size
        self._pitch = max(round(self._width * 0.037), self._size)
        self._barcode_width = min(barcode_width, self._width - 2 * self._pad)

    def render(self) -> None:
        """Draw the configured sections, then fit the paper to the transaction."""
        handlers = {
            Section.RECEIPT_ID: self._id,
            Section.STORE: self._store,
            Section.DETAILS: self._details,
            Section.ITEMS: self._items,
            Section.SUMMARY: self._summary,
            Section.PAYMENT: self._payment,
            Section.BARCODE: self._barcode,
            Section.FOOTER: self._footer,
        }
        for section in self._layout.sections:
            if (handler := handlers.get(section)) is not None:
                handler()
        self._canvas.crop_white_borders()
        self._canvas.pad_top(round(self._width * 0.061))
        self._canvas.pad_bottom(round(self._width * 0.086))

    def _cell(self, text: str, start: int, end: int, *, trailing: bool = False) -> None:
        size = self._canvas.fit_font_size(text, self._size, max_width=end - start)
        if trailing:
            pad = self._width - end
            self._canvas.text_right(text, font_size=size, pad=pad)
        else:
            self._canvas.text_at(text, x=start, font_size=size)

    def _line(self, text: str, *, center: bool = False) -> None:
        if center:
            limit = self._width - 2 * self._pad
            size = self._canvas.fit_font_size(text, self._size, max_width=limit)
            self._canvas.text(text, x_factor=2, font_size=size)
        else:
            self._cell(text, self._pad, self._width - self._pad)
        self._canvas.y += self._pitch

    def _value(self, text: str) -> str:
        return text

    def _amount(self, label: str, value: float, *, x: int) -> None:
        price_width = round(self._width * 0.16)
        boundary = self._width - self._pad - price_width
        self._cell(label, x, boundary)
        self._cell(f"{value:.2f}", boundary, self._width - self._pad, trailing=True)
        self._canvas.y += self._pitch

    def _id(self) -> None:
        self._line(f"ID #: {self._value(self._data.receipt_id)}")
        self._canvas.y += round(self._width * 0.080)

    def _store(self) -> None:
        text = self._data.store.upper()
        size = self._canvas.fit_font_size(
            text, round(self._width * 0.085), max_width=round(self._width * 0.85)
        )
        font = ImageFont.truetype(str(self._canvas.font_path), size)
        stroke = max(1, round(self._width * 0.0025))
        left, top, right, bottom = font.getbbox(text, direction="ltr", stroke_width=stroke)
        mask = Image.new("L", (right - left, bottom - top))
        ImageDraw.Draw(mask).text(
            (-left, -top), text, font=font, fill=255, direction="ltr", stroke_width=stroke
        )
        self._canvas.center_mask(mask)
        self._canvas.advance(round(self._width * 0.021))
        self._line("EVERYDAY GOODS. FAIR PRICES.", center=True)
        self._canvas.y += round(self._width * 0.026)

    def _details(self) -> None:
        self._line(self._value(self._data.phone), center=True)
        for line in self._data.address.upper().splitlines():
            self._line(line, center=True)
        labels = ("ST#", "OP#", "TE#", "TR#")
        values = (
            self._data.branch,
            self._checkout.lane_operator,
            self._data.checkout,
            self._data.receipt_id,
        )
        self._line(
            " ".join(
                f"{key} {self._value(value)}" for key, value in zip(labels, values, strict=True)
            )
        )

    def _items(self) -> None:
        code_start = round(self._width * 0.40)
        amount_start = round(self._width * 0.74)
        for item in self._data.items:
            tax_code = "0" if item.code == _GIFT_CARD_CODE else "T"
            self._cell(item.name, self._pad, code_start - self._pad)
            self._cell(item.code, code_start, amount_start - self._pad // 2)
            self._cell(
                self._value(f"{item.total:.2f} {tax_code}"),
                amount_start,
                self._width - self._pad,
                trailing=True,
            )
            self._canvas.y += self._pitch

    def _summary(self) -> None:
        align = round(self._width * 0.51)
        self._amount("SUBTOTAL", self._data.subtotal, x=align)
        if self._data.vat:
            self._amount("TAX", self._data.vat, x=align)
        self._amount("TOTAL", self._data.total, x=align)
        self._amount("CASH TEND", self._checkout.cash_tendered, x=align)
        self._amount("CHANGE DUE", self._checkout.change, x=align)

    def _payment(self) -> None:
        self._canvas.y += round(self._width * 0.037)
        card = self._checkout
        self._amount("SHOP CARD ACTIVATION", card.activation_amount, x=self._pad)
        for label, value in (
            ("ACCOUNT", f"************{card.account_last_four}"),
            ("APPR. CODE", card.approval_code),
            ("REF #", card.activation_reference),
        ):
            self._line(f"{label} {self._value(value)}")
        columns = (self._pad, round(self._width * 0.37), round(self._width * 0.70), self._width)
        bounds = tuple(pairwise(columns))
        for label, (start, end) in zip(("BEG BAL", "TRAN AMT", "END BAL"), bounds, strict=True):
            self._cell(label, start, end - self._pad)
        self._canvas.y += self._pitch
        balances = (card.beginning_balance, card.activation_amount, card.ending_balance)
        for balance, (start, end) in zip(balances, bounds, strict=True):
            self._cell(f"{balance:.2f}", start, end - self._pad)
        self._canvas.y += self._pitch
        self._line(self._value(f"{self._data.date}   {self._data.time}"))

    def _barcode(self) -> None:
        self._canvas.y += round(self._width * 0.042)
        self._line(f"TC# {self._value(self._data.barcode)}", center=True)
        self._canvas.y += round(self._width * 0.016)
        mask = code128_mask(
            self._data.barcode,
            width=self._barcode_width,
            height=round(self._width * 0.17),
        )
        self._canvas.center_mask(mask)
        self._canvas.advance(round(self._width * 0.05))

    def _footer(self) -> None:
        self._line("THANK YOU FOR SHOPPING WITH US", center=True)
        self._line("KEEP THIS SLIP FOR YOUR RECORDS", center=True)
