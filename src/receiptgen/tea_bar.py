"""Generate and render a Singapore tea-bar queue ticket."""

from __future__ import annotations

import math
import random
from decimal import ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING, Literal

from PIL import ImageDraw, ImageFont
from pydantic import BaseModel, ConfigDict, Field

from .canvas import Canvas
from .config import ReceiptConfig
from .identifiers import random_barcode, random_product_code, random_receipt_id
from .layout import Layout

if TYPE_CHECKING:
    from .models import ReceiptData

_MENU_EN: tuple[tuple[str, int], ...] = (
    ("Osmanthus Oolong Latte", 740),
    ("Jasmine Green Tea", 580),
    ("Brown Sugar Boba Milk", 690),
    ("Tie Guan Yin Latte", 630),
    ("Rose Milk Tea", 660),
    ("Passionfruit Green Tea", 620),
    ("Oolong Milk Tea", 640),
    ("Matcha Latte", 720),
    ("Honey Lemon Tea", 550),
    ("Taro Milk Tea", 680),
    ("Lychee Oolong", 610),
    ("Coconut Jasmine Tea", 600),
)

_MENU_HE: tuple[tuple[str, int], ...] = (
    ("לאטה אולונג אוסמנטוס", 740),
    ("תה ירוק יסמין", 580),
    ("חלב בובה סוכר חום", 690),
    ("לאטה טיה גואן", 630),
    ("תה חלב ורדים", 660),
    ("תה ירוק פסיפלורה", 620),
    ("תה חלב אולונג", 640),
    ("לאטה מאצ׳ה", 720),
    ("תה לימון ודבש", 550),
    ("תה חלב טארו", 680),
    ("תה אולונג קר", 610),
    ("תה יסמין קוקוס", 600),
)

_SUGAR_EN = ("Sugar 0%", "Sugar 25%", "Sugar 50%", "Sugar 75%", "Sugar 100%")
_ICE_EN = ("No Ice", "Less Ice", "Normal Ice")
_SUGAR_HE = ("סוכר 0%", "סוכר 25%", "סוכר 50%", "סוכר 75%", "סוכר 100%")
_ICE_HE = ("בלי קרח", "פחות קרח", "קרח רגיל")

_ADDRESSES_EN: tuple[tuple[str, ...], ...] = (
    ("18 COLLYER QUAY #01-04", "SINGAPORE 049317"),
    ("12 MARINA WALK #02-11", "MARINA BAY LINK", "SINGAPORE 018982"),
    ("89 ORCHARD ROAD #01-23", "SINGAPORE 238839"),
    ("5 TIONG BAHRU ROAD #01-08", "TIONG BAHRU ESTATE", "SINGAPORE 168733"),
    ("33 CIRCULAR ROAD #01-02", "SINGAPORE 049399"),
)

_ADDRESSES_HE: tuple[tuple[str, ...], ...] = (
    ("רחוב הרצל 42", "תל אביב-יפו 6511101"),
    ("דרך נמיר 18", "מגדלי נמיר", "תל אביב-יפו 6701101"),
    ("רחוב אבן גבירול 61", "תל אביב-יפו 6423301"),
    ("רחוב שינקין 24", "נווה צדק", "תל אביב-יפו 6523201"),
)

_FOOTERS_EN: tuple[tuple[str, str], ...] = (
    ("Thank You For Patronizing!", "Please Come Again!"),
    ("Thank You!", "See You Again Soon!"),
    ("Thank You For Visiting!", "Have A Nice Day!"),
)

_FOOTERS_HE: tuple[tuple[str, str], ...] = (
    ("תודה שביקרתם!", "נשמח לראותכם שוב!"),
    ("תודה רבה!", "יום נעים!"),
    ("תודה על ההזמנה!", "להתראות בקרוב!"),
)


class TeaBarDetails(BaseModel):
    """POS fields printed on a tea-bar queue ticket."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    language: Literal["english", "hebrew"]
    tax_id: str
    queue_no: str = Field(pattern=r"^\d{3}$")
    order_type: str
    terminal: str
    shift: int = Field(ge=1)
    pax: int = Field(ge=1)
    cashier: str
    discount_rate: int = Field(ge=1, le=100)
    discount: float = Field(ge=0)
    subtotal_after_discount: float = Field(ge=0)
    timestamp: str
    footer: tuple[str, str]


def _rng(seed: int, component: str) -> random.Random:
    """Create a stable stream independent of the other ticket components."""
    return random.Random(f"{seed}:tea-bar:{component}")


def build_data(config: ReceiptConfig, *, seed: int) -> ReceiptData:
    """Build a fictional tea-bar order with reconciled discount and GST."""
    from .models import ItemModifier, LineItem, ReceiptData

    hebrew = config.language == "hebrew"
    identity_rng = _rng(seed, "identity")
    basket_rng = _rng(seed, "basket")
    transaction_rng = _rng(seed, "transaction")
    date_rng = _rng(seed, "date")
    register_rng = _rng(seed, "register")
    discount_rng = _rng(seed, "discount")
    footer_rng = _rng(seed, "footer")

    menu = _MENU_HE if hebrew else _MENU_EN
    count = basket_rng.randint(config.min_items, config.max_items)
    selected = (
        basket_rng.sample(menu, k=count)
        if count <= len(menu)
        else [basket_rng.choice(menu) for _ in range(count)]
    )
    sugar = _SUGAR_HE if hebrew else _SUGAR_EN
    ice = _ICE_HE if hebrew else _ICE_EN

    items: list[LineItem] = []
    for name, price in selected:
        quantity = basket_rng.choices((1, 2), weights=(8, 2), k=1)[0]
        modifiers: list[ItemModifier] = []
        if basket_rng.random() < 0.85:
            modifiers.append(ItemModifier(name=basket_rng.choice(sugar)))
        if basket_rng.random() < 0.85:
            modifiers.append(ItemModifier(name=basket_rng.choice(ice)))
        items.append(
            LineItem(
                code=random_product_code(basket_rng),
                name=name,
                quantity=quantity,
                unit_price=price / 100,
                total=quantity * price / 100,
                weighed=False,
                modifiers=tuple(modifiers),
            )
        )

    subtotal = sum((Decimal(str(item.total)) for item in items), Decimal(0))
    discount_rate = discount_rng.choices((5, 10), weights=(8, 2), k=1)[0]
    discount = (subtotal * discount_rate / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    taxable = subtotal - discount
    tax = (taxable * Decimal(str(config.vat_rate))).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    total = taxable + tax

    if hebrew:
        store = "מוס ליף - בר תה"
        address = "\n".join(identity_rng.choice(_ADDRESSES_HE))
        tax_id = "515123456"
        phone = (
            f"03-{identity_rng.randrange(100, 1000):03d}-{identity_rng.randrange(1000, 10000):04d}"
        )
        order_type = transaction_rng.choice(("לקחת", "לקחת", "במקום"))
        payment = transaction_rng.choice(("כרטיס אשראי", "ויזה", "מאסטרקארד", "מזומן"))
        cashier = transaction_rng.choice(("דנה", "אורי", "נועה"))
        footer = footer_rng.choice(_FOOTERS_HE)
    else:
        store = "MOSS LEAF TEA BAR"
        address = "\n".join(identity_rng.choice(_ADDRESSES_EN))
        tax_id = "202412345K"
        phone = f"+65 6000 {identity_rng.randrange(1000, 10000):04d}"
        cashier = "CASHIER"
        order_type = transaction_rng.choice(("Take Away", "Take Away", "Dine In"))
        payment = transaction_rng.choice(("Master Card", "VISA", "NETS", "Cash"))
        footer = footer_rng.choice(_FOOTERS_EN)

    year = date_rng.randint(2023, 2025)
    month = date_rng.randint(1, 12)
    day = date_rng.randint(1, 28)
    hour = date_rng.randint(10, 21)
    minute = date_rng.randint(0, 59)
    second = date_rng.randint(0, 59)
    if hebrew:
        date = f"{day:02d}/{month:02d}/{year}"
        timestamp = f"{day:02d}/{month:02d}/{year % 100:02d} {hour:02d}:{minute:02d}:{second:02d}"
    else:
        months = (
            "Jan",
            "Feb",
            "Mar",
            "Apr",
            "May",
            "Jun",
            "Jul",
            "Aug",
            "Sep",
            "Oct",
            "Nov",
            "Dec",
        )
        date = f"{day:02d}-{months[month - 1]}-{year}"
        timestamp = f"{day:02d}-{month:02d}-{year % 100:02d} {hour:02d}:{minute:02d}:{second:02d}"

    queue_no = f"{transaction_rng.randint(1, 999):03d}"
    branch = transaction_rng.randint(1, 3)
    terminal = (
        f"MLB_TLV_{branch:02d}"
        if hebrew
        else f"{identity_rng.choice(('ORC', 'MBW', 'CQY', 'TBR', 'CIR'))}_"
        f"{identity_rng.choice(('ORC', 'MBW', 'CQY', 'TBR', 'CIR'))}_{branch:02d}"
    )
    receipt_id = random_receipt_id(transaction_rng)

    return ReceiptData(
        store=store,
        date=date,
        time=f"{hour:02d}:{minute:02d}:{second:02d}",
        receipt_id=receipt_id,
        branch=str(branch),
        checkout=str(branch),
        phone=phone,
        fax=phone,
        address=address,
        email="hello@mossleaf.example",
        domain="mossleaf.example",
        items=tuple(items),
        subtotal=float(subtotal),
        vat_rate=config.vat_rate,
        vat=float(tax),
        total=float(total),
        barcode=random_barcode(transaction_rng),
        payment_method=payment,
        order_number=queue_no,
        tea_bar=TeaBarDetails(
            language=config.language,
            tax_id=tax_id,
            queue_no=queue_no,
            order_type=order_type,
            terminal=terminal,
            shift=register_rng.randint(1, 3),
            pax=transaction_rng.randint(1, 4),
            cashier=cashier,
            discount_rate=discount_rate,
            discount=float(discount),
            subtotal_after_discount=float(taxable),
            timestamp=timestamp,
            footer=footer,
        ),
    )


_LABELS: dict[str, dict[str, str]] = {
    "english": {
        "queue": "Queue No:",
        "tax_id": "GST NO :",
        "receipt": "Receipt No.",
        "shift": "Shift No.",
        "pax": "PAX :",
        "cashier": "Cashier:",
        "items": "QTY ITEM NAME",
        "amount": "AMOUNT",
        "subtotal": "Sub Total",
        "discount": "Transaction",
        "after": "Sub total Aft Disc",
        "gst": "GST",
        "total": "Grand Total",
    },
    "hebrew": {
        "queue": "מס׳ תור:",
        "tax_id": "ע.מ:",
        "receipt": "מס׳ קבלה",
        "shift": "משמרת",
        "pax": "סועדים :",
        "cashier": "קופאי:",
        "items": "כמות פריט",
        "amount": "סכום",
        "subtotal": "סכום ביניים",
        "discount": "הנחה",
        "after": "לאחר הנחה",
        "gst": "מע״מ",
        "total": "סה״כ",
    },
}


class TeaBarRenderer:
    """Draw a queue number, POS metadata grid, item table, and GST totals."""

    def __init__(self, data: ReceiptData, layout: Layout, canvas: Canvas, *, language: str) -> None:
        """Store the generated order and resolve the localized labels."""
        if data.tea_bar is None:
            raise ValueError("tea-bar rendering requires tea-bar order details")
        self.data = data
        self.check = data.tea_bar
        self.layout = layout
        self.canvas = canvas
        self.width = canvas.width
        self.language = language
        self.labels = _LABELS[language]
        self.rtl = language == "hebrew"
        self.size = layout.text_size
        self.pitch = round(self.size * 1.33)
        self.left = round(self.width * (0.132 if self.rtl else 0.042))
        self.right = round(self.width * (0.042 if self.rtl else 0.132))
        self.content_left = self.left
        self.content_right = self.width - self.right
        self.content_width = self.content_right - self.content_left
        self.qty_col = round(self.width * 0.087)
        self.item_amount_col = round(self.width * 0.12)
        self.total_label_col = round(self.width * 0.175)
        self.modifier_indent = round(self.width * 0.03)

    def render(self) -> None:
        """Draw the receipt in the approved section order."""
        self._logo()
        self._header()
        self._queue()
        self._metadata()
        self._items()
        self._totals()
        self._payment()
        self._footer()
        self.canvas.crop_white_borders()
        self.canvas.pad_top(round(self.width * 0.105))
        self.canvas.pad_bottom(round(self.width * 0.02))

    def _logo(self) -> None:
        """Draw the original leaf roundel."""
        draw = ImageDraw.Draw(self.canvas.image)
        ink = self.canvas.ink
        diameter = round(self.width * 0.2)
        cx = self.width // 2
        top = self.canvas.y
        cy = top + diameter // 2
        radius = diameter // 2
        draw.ellipse(
            (cx - radius, cy - radius, cx + radius, cy + radius),
            outline=ink,
            width=max(2, round(self.width * 0.006)),
        )

        half = round(diameter * 0.195)
        leaf_top = cy - round(diameter * 0.31)
        leaf_bottom = cy + round(diameter * 0.28)
        steps = 40
        left_edge = [
            (
                cx - half * math.sin(math.pi * step / steps),
                leaf_top + (leaf_bottom - leaf_top) * step / steps,
            )
            for step in range(steps + 1)
        ]
        right_edge = [
            (
                cx + half * math.sin(math.pi * step / steps),
                leaf_bottom - (leaf_bottom - leaf_top) * step / steps,
            )
            for step in range(steps + 1)
        ]
        stroke = max(2, round(self.width * 0.006))
        draw.line(left_edge + right_edge, fill=ink, width=stroke, joint="curve")
        draw.line(
            (cx, leaf_top + stroke, cx, leaf_bottom - stroke),
            fill=ink,
            width=max(1, stroke - 1),
        )
        draw.line(
            (cx, leaf_bottom - stroke, cx, leaf_bottom + round(diameter * 0.07)),
            fill=ink,
            width=stroke,
        )
        steam = round(diameter * 0.22)
        draw.arc(
            (cx - steam, cy - steam * 1.65, cx - steam // 4, cy - steam * 0.9),
            250,
            70,
            fill=ink,
            width=max(1, stroke - 1),
        )
        draw.arc(
            (cx + steam // 4, cy - steam * 1.65, cx + steam, cy - steam * 0.9),
            110,
            290,
            fill=ink,
            width=max(1, stroke - 1),
        )
        self.canvas.y = top + diameter + round(self.width * 0.10)

    def _header(self) -> None:
        """Draw the brand, address, and tax registration."""
        self._center(self.data.store, round(self.size * 1.1))
        for line in self.data.address.splitlines():
            self._center(line, self.size - 1)
        self._center(f"{self.labels['tax_id']} {self.check.tax_id}", self.size - 1)
        self.canvas.y += round(self.pitch * 2.7)

    def _queue(self) -> None:
        """Draw the oversized queue number and the order type."""
        self._center(
            f"{self.labels['queue']} {self.check.queue_no}",
            round(self.size * 1.85),
            extra=round(self.pitch * 0.9),
        )
        self._center(self.check.order_type, self.size)
        self.canvas.y += round(self.pitch * 0.7)

    def _metadata(self) -> None:
        """Draw the two-column receipt, shift, PAX, cashier, and timestamp grid."""
        sep = " " if self.rtl else ""
        rows = (
            (f"{self.labels['receipt']}{sep}{self.data.receipt_id}", self.check.terminal),
            (f"{self.labels['shift']}{sep}{self.check.shift}", self.data.date),
            (f"{self.labels['pax']} {self.check.pax}", ""),
            (f"{self.labels['cashier']}{self.check.cashier}", self.check.timestamp),
        )
        for start, end in rows:
            self._meta_row(start, end)
        self.canvas.y += round(self.pitch * 1.2)

    def _meta_row(self, start: str, end: str) -> None:
        """Draw one metadata row with the label on the reading-start side."""
        max_width = (self.content_width - round(self.width * 0.03)) // 2
        if self.rtl:
            self._right(start, self.right, max_width)
            if end:
                self._left(end, self.left, max_width, ltr=True)
        else:
            self._left(start, self.left, max_width)
            if end:
                self._right(end, self.right, max_width, ltr=True)
        self.canvas.y += self.pitch

    def _items(self) -> None:
        """Draw the quantity, item name, amount header, rows, and modifiers."""
        self._start(self.labels["items"])
        self._end(self.labels["amount"])
        self.canvas.y += self.pitch
        self._rule()

        for item in self.data.items:
            name_width = (
                self.content_right
                - self.item_amount_col
                - (self.left + self.qty_col)
                - round(self.width * 0.015)
            )
            name = self._truncate(item.name, name_width)
            quantity = f"{int(item.quantity)}"
            amount = f"{item.total:.2f}"
            if self.rtl:
                self._right(quantity, self.right)
                self._right(name, self.right + self.qty_col)
                self._left(amount, self.left)
            else:
                self._left(quantity, self.left)
                self._left(name, self.left + self.qty_col)
                self._right(amount, self.right)
            self.canvas.y += self.pitch
            for modifier in item.modifiers:
                if self.rtl:
                    pad = self.right + self.qty_col + self.modifier_indent
                    self._right("**", pad)
                    self._right(
                        modifier.name,
                        pad + round(self.width * 0.065),
                    )
                else:
                    self._left(
                        f"**{modifier.name}",
                        self.left + self.qty_col + self.modifier_indent,
                    )
                self.canvas.y += self.pitch

        self._rule()

    def _totals(self) -> None:
        """Draw the subtotal, percentage discount, tax, and grand total."""
        rows = (
            (self.labels["subtotal"], f"{self.data.subtotal:.2f}"),
            (
                f"{self.labels['discount']} ({self.check.discount_rate:.2f}%)",
                f"({self.check.discount:.2f})",
            ),
            (self.labels["after"], f"{self.check.subtotal_after_discount:.2f}"),
            (self.labels["gst"], f"{self.data.vat:.2f}"),
            (self.labels["total"], f"{self.data.total:.2f}"),
        )
        for label, amount in rows:
            self._total_row(label, amount)
        self.canvas.y += round(self.pitch * 1.2)

    def _total_row(self, label: str, amount: str) -> None:
        """Draw one label-and-amount row using the mirrored totals columns."""
        if self.rtl:
            self._left(label, self.content_left + self.total_label_col)
            self._left(amount, self.content_left)
        else:
            self._right(label, self.right + self.total_label_col)
            self._right(amount, self.right)
        self.canvas.y += self.pitch

    def _payment(self) -> None:
        """Draw the tender label and its amount."""
        self._total_row(self.data.payment_method or self.labels["total"], f"{self.data.total:.2f}")
        self.canvas.y += round(self.pitch * 2.0)

    def _footer(self) -> None:
        """Draw the two centered thank-you lines."""
        self._center(self.check.footer[0], self.size)
        self._center(self.check.footer[1], self.size)

    def _center(self, text: str, size: int, *, extra: int = 0) -> None:
        """Draw one centered line and advance past it."""
        fitted = self.canvas.fit_font_size(text, size, max_width=self.content_width)
        self.canvas.text(text, x_factor=2, font_size=fitted)
        self.canvas.y += self.pitch + extra

    def _left(self, text: str, x: int, max_width: int | None = None, *, ltr: bool = False) -> None:
        """Draw one reading-start line at an explicit x position."""
        fitted = self.canvas.fit_font_size(
            text,
            self.size,
            max_width=max_width or self.content_width,
        )
        self.canvas.text_at(
            text,
            x=x,
            font_size=fitted,
            direction="ltr" if ltr else None,
        )

    def _right(
        self,
        text: str,
        pad: int,
        max_width: int | None = None,
        *,
        ltr: bool = False,
    ) -> None:
        """Draw one line flush to the reading-end margin."""
        fitted = self.canvas.fit_font_size(
            text,
            self.size,
            max_width=max_width or self.content_width,
        )
        self.canvas.text_right(
            text,
            font_size=fitted,
            pad=pad,
            direction="ltr" if ltr else None,
        )

    def _start(self, text: str) -> None:
        """Draw a line on the reading-start side of the content column."""
        if self.rtl:
            self._right(text, self.right)
        else:
            self._left(text, self.left)

    def _end(self, text: str) -> None:
        """Draw a line in the reading-end column."""
        if self.rtl:
            self._left(text, self.left)
        else:
            self._right(text, self.right)

    def _rule(self) -> None:
        """Draw a dashed separator across the content column."""
        draw = ImageDraw.Draw(self.canvas.image)
        dash = max(3, round(self.width * 0.008))
        gap = max(3, round(self.width * 0.01))
        x = self.content_left
        while x < self.content_right:
            draw.line(
                (x, self.canvas.y, min(x + dash, self.content_right), self.canvas.y),
                fill=self.canvas.ink,
                width=1,
            )
            x += dash + gap
        self.canvas.y += round(self.pitch * 0.45)

    def _truncate(self, text: str, max_width: int) -> str:
        """Trim a long item name with the reference's two-dot suffix."""
        font = ImageFont.truetype(str(self.canvas.font_path), self.size)
        if font.getlength(text) <= max_width:
            return text
        trimmed = text
        while trimmed and font.getlength(f"{trimmed}..") > max_width:
            trimmed = trimmed[:-1]
        return f"{trimmed.rstrip()}.."
