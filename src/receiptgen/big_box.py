"""Generate and typeset a fictional big-box gift-card checkout."""

from __future__ import annotations

import random
from decimal import ROUND_HALF_UP, Decimal
from itertools import pairwise

from PIL import Image, ImageDraw, ImageFont

from .barcode import code128_mask
from .canvas import Canvas
from .config import ReceiptConfig
from .identifiers import random_time, random_us_date
from .layout import Layout, Section
from .models import BigBoxCheckout, LineItem, ReceiptData

_BRANCHES = (
    (
        "0142",
        "820 Market Ridge Way\nBrookmere, OH 43000",
        "דרך מרקט רידג׳ 820\nברוקמיר, אוהיו 43000",  # noqa: RUF001
        "(614) 555-0142",
    ),
    (
        "0281",
        "155 Valley Crossing\nPine Hollow, NC 27000",
        "דרך ואלי קרוסינג 155\nפיין הולו, צפון קרוליינה 27000",  # noqa: RUF001
        "(336) 555-0181",
    ),
    (
        "0327",
        "421 Orchard Circle\nOakcrest, TX 75000",
        "רחוב אורצ׳רד 421\nאוקרסט, טקסס 75000",  # noqa: RUF001
        "(469) 555-0127",
    ),
)
_GIFT_VALUES = (2000, 2500, 3000, 5000, 7500, 10000)
_PRODUCTS = (
    ("PAPER TOWEL", "מגבות נייר", 329),
    ("DISH SOAP", "סבון כלים", 278),
    ("TRAIL MIX", "תערובת אגוזים", 498),
    ("LED BULB", "נורת לד", 647),
    ("HAND TOWEL", "מגבת ידיים", 588),
    ("NOTEBOOK", "מחברת", 179),
    ("SOAP BAR", "סבון מוצק", 149),
    ("BATTERIES", "סוללות", 742),
)
_GIFT_CARD_CODE = "990000000000"
_HEBREW_LABELS = {
    "ID #": "מס׳ מזהה",
    "EVERYDAY GOODS. FAIR PRICES.": "מוצרים ליום יום במחירים הוגנים",
    "SUBTOTAL": "סכום ביניים",
    "TAX": "מס מכירה",
    "TOTAL": "סה״כ בדולר",
    "CASH TEND": "מזומן שהתקבל",
    "CHANGE DUE": "עודף",
    "SHOP CARD ACTIVATION": "הפעלת כרטיס מתנה",
    "ACCOUNT": "מס׳ כרטיס",
    "APPR. CODE": "קוד אישור",
    "REF #": "מס׳ אסמכתה",
    "BEG BAL": "יתרת פתיחה",
    "TRAN AMT": "סכום טעינה",
    "END BAL": "יתרת סיום",
    "TC#": "קוד עסקה",
    "THANK YOU FOR SHOPPING WITH US": "תודה שקניתם אצלנו",
    "KEEP THIS SLIP FOR YOUR RECORDS": "נא לשמור את הקבלה",
}


def build_big_box_data(config: ReceiptConfig, seed: int) -> ReceiptData:
    """Build a cash purchase and reconcile its activation, tax, and tender."""
    identity = random.Random(f"{seed}:big-box:identity")
    branch, en_address, he_address, phone = identity.choice(_BRANCHES)
    hebrew = config.language == "hebrew"

    basket = random.Random(f"{seed}:big-box:basket")
    item_count = basket.randint(config.min_items, config.max_items)
    activation = random.Random(f"{seed}:big-box:activation")
    gift_cents = activation.choice(_GIFT_VALUES)
    products = basket.choices(range(len(_PRODUCTS)), k=item_count - 1)
    items = [
        LineItem(
            code=_GIFT_CARD_CODE,
            name="כרטיס מתנה" if hebrew else "GIFT CARD",
            quantity=1,
            unit_price=gift_cents / 100,
            total=gift_cents / 100,
            weighed=False,
        )
    ]
    merchandise_cents = 0
    for index in products:
        en_name, he_name, cents = _PRODUCTS[index]
        merchandise_cents += cents
        items.append(
            LineItem(
                code=f"990000000{index + 1:03d}",
                name=he_name if hebrew else en_name,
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
        store="מרקט רידג׳" if hebrew else "Market Ridge",
        date=date,
        receipt_id=receipt_id,
        branch=branch,
        checkout=checkout,
        phone=phone,
        fax="",
        address=he_address if hebrew else en_address,
        email="",
        domain="marketridge.example",
        items=tuple(items),
        subtotal=subtotal_cents / 100,
        vat_rate=config.vat_rate,
        vat=tax_cents / 100,
        total=total_cents / 100,
        barcode=f"{branch}{checkout}{receipt_id}",
        time=time,
        payment_method="מזומן" if hebrew else "CASH",
        big_box=BigBoxCheckout(
            language="hebrew" if hebrew else "english",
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
        self._rtl = data.big_box.language == "hebrew"
        self._pitch = max(round(self._width * (0.042 if self._rtl else 0.037)), self._size)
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
        if self._rtl != trailing:
            pad = start if self._rtl else self._width - end
            self._canvas.text_right(text, font_size=size, pad=pad)
        else:
            x = self._width - end if self._rtl else start
            self._canvas.text_at(text, x=x, font_size=size)

    def _line(self, text: str, *, center: bool = False) -> None:
        if center:
            limit = self._width - 2 * self._pad
            size = self._canvas.fit_font_size(text, self._size, max_width=limit)
            self._canvas.text(text, x_factor=2, font_size=size)
        else:
            self._cell(text, self._pad, self._width - self._pad)
        self._canvas.y += self._pitch

    def _label(self, text: str) -> str:
        return _HEBREW_LABELS[text] if self._rtl else text

    def _value(self, text: str) -> str:
        # Keep numeric groups and account masks in reading order inside Hebrew lines.
        return f"\u2066{text}\u2069" if self._rtl else text

    def _amount(self, label: str, value: float, *, x: int) -> None:
        price_width = round(self._width * 0.16)
        boundary = self._width - self._pad - price_width
        self._cell(self._label(label), x, boundary)
        self._cell(f"{value:.2f}", boundary, self._width - self._pad, trailing=True)
        self._canvas.y += self._pitch

    def _id(self) -> None:
        self._line(f"{self._label('ID #')}: {self._value(self._data.receipt_id)}")
        self._canvas.y += round(self._width * 0.080)

    def _store(self) -> None:
        text = self._data.store.upper()
        size = self._canvas.fit_font_size(
            text, round(self._width * 0.085), max_width=round(self._width * 0.85)
        )
        font = ImageFont.truetype(str(self._canvas.font_path), size)
        stroke = max(1, round(self._width * 0.0025))
        direction = "rtl" if self._rtl else "ltr"
        left, top, right, bottom = font.getbbox(text, direction=direction, stroke_width=stroke)
        mask = Image.new("L", (right - left, bottom - top))
        ImageDraw.Draw(mask).text(
            (-left, -top), text, font=font, fill=255, direction=direction, stroke_width=stroke
        )
        self._canvas.center_mask(mask)
        self._canvas.advance(round(self._width * 0.021))
        self._line(self._label("EVERYDAY GOODS. FAIR PRICES."), center=True)
        self._canvas.y += round(self._width * 0.026)

    def _details(self) -> None:
        self._line(self._value(self._data.phone), center=True)
        for line in self._data.address.upper().splitlines():
            self._line(line, center=True)
        labels = ("סניף", "מפעיל", "קופה", "עסקה") if self._rtl else ("ST#", "OP#", "TE#", "TR#")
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
            self._line(f"{self._label(label)} {self._value(value)}")
        columns = (self._pad, round(self._width * 0.37), round(self._width * 0.70), self._width)
        bounds = tuple(pairwise(columns))
        for label, (start, end) in zip(("BEG BAL", "TRAN AMT", "END BAL"), bounds, strict=True):
            self._cell(self._label(label), start, end - self._pad)
        self._canvas.y += self._pitch
        balances = (card.beginning_balance, card.activation_amount, card.ending_balance)
        for balance, (start, end) in zip(balances, bounds, strict=True):
            self._cell(f"{balance:.2f}", start, end - self._pad)
        self._canvas.y += self._pitch
        self._line(self._value(f"{self._data.date}   {self._data.time}"))

    def _barcode(self) -> None:
        self._canvas.y += round(self._width * 0.042)
        self._line(f"{self._label('TC#')} {self._value(self._data.barcode)}", center=True)
        self._canvas.y += round(self._width * 0.016)
        mask = code128_mask(
            self._data.barcode,
            width=self._barcode_width,
            height=round(self._width * 0.17),
        )
        self._canvas.center_mask(mask)
        self._canvas.advance(round(self._width * 0.05))

    def _footer(self) -> None:
        self._line(self._label("THANK YOU FOR SHOPPING WITH US"), center=True)
        self._line(self._label("KEEP THIS SLIP FOR YOUR RECORDS"), center=True)
