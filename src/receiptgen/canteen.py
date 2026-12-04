"""Build and typeset a paid UK canteen receipt with VAT-inclusive prices."""

from __future__ import annotations

import random
from decimal import ROUND_HALF_UP, Decimal

from PIL import Image, ImageDraw, ImageFont

from .canvas import Canvas
from .config import ReceiptConfig
from .identifiers import random_receipt_id, random_time
from .layout import Layout, Section
from .models import CanteenCheckout, LineItem, ReceiptData

# Fictional locations and identifiers. Menu prices are gross, in integer pence.
_MERCHANTS = (
    ("Bramble Canteen", "מזנון ברמבל", "18 Millwick Lane\nBramble Quarter", "ברמבל", "031"),
    ("Larch Kitchen", "מטבח לארץ׳", "42 Merefold Road\nLarch Works", "לארץ׳", "042"),
    ("Alder Dining Hall", "חדר אוכל אלדר", "7 Fenwick Yard\nAlder Exchange", "אלדר", "057"),
)
_MENU = (
    ("Fish & Chips", "דג וצ׳יפס", 625),
    ("Sausage Roll", "מאפה נקניקייה", 215),
    ("Leek Soup", "מרק כרישה", 315),
    ("Jacket Potato", "תפוח אדמה אפוי", 435),
    ("Cheese Toastie", "טוסט גבינה", 395),  # noqa: RUF001
    ("Roast Chicken", "עוף צלוי", 650),
    ("Garden Peas", "אפונת גינה", 125),
    ("Apple Crumble", "קראמבל תפוחים", 275),
    ("Custard Pot", "קרם וניל", 120),
    ("Fruit Scone", "סקון פירות", 155),
    ("Shortbread", "עוגיית חמאה", 95),
    ("Breakfast Tea", "תה אנגלי", 145),
    ("Flat White", "פלאט וייט", 235),  # noqa: RUF001
    ("Still Water", "מים מינרליים", 115),
    ("Elderflower Soda", "סודה פרחי סמבוק", 195),
    ("Orchard Cider", "סיידר תפוחים", 375),
)
_CASHIERS = (
    ("MARLEY", "מארלי"),
    ("ELLIS", "אליס"),
    ("ROWAN", "רואן"),
    ("KIT", "קיט"),
    ("FINN", "פין"),
    ("BLAIR", "בלייר"),
)


def build_canteen_data(
    config: ReceiptConfig, rng: random.Random, *, seed: int | None
) -> ReceiptData:
    """Create a paid order, extracting invoice VAT once from the gross total."""
    transaction_seed = rng.getrandbits(64) if seed is None else seed
    identity = random.Random(f"{transaction_seed}:canteen:identity")
    basket = random.Random(f"{transaction_seed}:canteen:basket")
    tender = random.Random(f"{transaction_seed}:canteen:tender")
    hebrew = config.language == "hebrew"
    english_store, hebrew_store, address, hebrew_mark, branch = identity.choice(_MERCHANTS)
    slug = english_store.split()[0]
    count = basket.randint(config.min_items, config.max_items)
    menu = tuple(enumerate(_MENU, start=1))
    picked = basket.sample(menu, min(count, len(menu)))
    picked.extend(basket.choices(menu, k=count - len(picked)))
    rows = []
    gross = 0
    for code, (english_name, hebrew_name, price) in picked:
        quantity = basket.choices((1, 2, 3), weights=(80, 17, 3))[0]
        line_total = quantity * price
        gross += line_total
        rows.append(
            LineItem(
                code=f"C{code:03d}",
                name=hebrew_name if hebrew else english_name,
                quantity=quantity,
                unit_price=price / 100,
                total=line_total / 100,
                weighed=False,
            )
        )
    rate = Decimal(str(config.vat_rate))
    vat = int((Decimal(gross) * rate / (1 + rate)).quantize(Decimal(1), ROUND_HALF_UP))
    year = identity.randint(2023, 2025)
    month = identity.randint(1, 12)
    day = identity.randint(1, 28)
    return ReceiptData(
        store=hebrew_store if hebrew else english_store,
        address=address,
        domain=f"{slug.lower()}.example",
        phone="",
        fax="",
        email="",
        branch=branch,
        checkout=str(identity.randint(1, 6)),
        date=f"{day:02d}/{month:02d}/{year}",
        time=random_time(identity),
        receipt_id=random_receipt_id(identity),
        barcode="",
        items=tuple(rows),
        subtotal=(gross - vat) / 100,
        vat_rate=config.vat_rate,
        vat=vat / 100,
        total=gross / 100,
        payment_method=tender.choice(("VISA", "MASTERCARD")),
        canteen=CanteenCheckout(
            language="hebrew" if hebrew else "english",
            wordmark=hebrew_mark if hebrew else slug.upper(),
            vat_reference=f"GB DEMO-{branch}",
            card_last_four=f"{tender.randrange(10_000):04d}",
            cashless_tendered=gross / 100,
            cashier=identity.choice(_CASHIERS)[int(hebrew)],
        ),
    )


class CanteenRenderer:
    """Print a narrow gross-price table, net/VAT summary, and card closeout."""

    def __init__(self, data: ReceiptData, layout: Layout, canvas: Canvas) -> None:
        """Resolve paper-relative column positions and line pitch."""
        if data.canteen is None:
            raise ValueError("a canteen receipt needs canteen checkout data")
        self._data = data
        self._checkout = data.canteen
        self._rtl = self._checkout.language == "hebrew"
        self._layout = layout
        self._canvas = canvas
        self._width = layout.width
        self._margin = round(layout.width * 0.047)
        self._name_x = round(layout.width * 0.14)
        self._price_right = round(layout.width * 0.73)
        self._gap = round(layout.width * 0.022)
        self._total_width = self._width - self._margin - self._price_right - self._gap
        self._total_right = (
            self._margin + self._total_width if self._rtl else self._width - self._margin
        )
        self._size = layout.text_size
        self._pitch = max(round(layout.width * 0.045), self._size + 2)

    def render(self) -> None:
        """Render selected sections and trim the unused paper below the till."""
        handlers = {
            Section.STORE: self._store,
            Section.DETAILS: self._details,
            Section.ITEMS: self._items,
            Section.SUMMARY: self._summary,
            Section.PAYMENT: self._payment,
            Section.RECEIPT_ID: self._transaction,
        }
        for section in self._layout.sections:
            handler = handlers.get(section)
            if handler is not None:
                handler()
        self._canvas.crop_white_borders()
        self._canvas.pad_top(round(self._width * 0.13))
        self._canvas.pad_bottom(round(self._width * 0.06))

    def _store(self) -> None:
        badge = Image.new("L", (round(self._width * 0.42), round(self._width * 0.14)), 255)
        name = self._checkout.wordmark
        font_size = self._canvas.fit_font_size(
            name, round(badge.height * 0.48), max_width=round(badge.width * 0.82)
        )
        font = ImageFont.truetype(str(self._canvas.font_path), size=font_size)
        left, top, right, bottom = font.getbbox(name)
        ImageDraw.Draw(badge).text(
            ((badge.width - right - left) // 2, (badge.height - bottom - top) // 2),
            name,
            font=font,
            fill=0,
        )
        self._canvas.center_mask(badge)
        self._canvas.y += badge.height + round(self._width * 0.075)

    def _details(self) -> None:
        self._center(self._data.store.upper())
        for line in self._data.address.upper().splitlines():
            self._center(line, direction="ltr")
        self._center(f"{self._localized('VAT:', 'מע״מ:')} {self._checkout.vat_reference}")

    def _center(self, line: str, *, direction: str | None = None) -> None:
        font_size = self._canvas.fit_font_size(
            line, self._size, max_width=self._width - 2 * self._margin
        )
        self._canvas.text(line, x_factor=2, font_size=font_size, direction=direction)
        self._canvas.y += self._pitch

    def _rule(self) -> None:
        self._canvas.rule(font_size=self._size, pad=self._margin)
        self._canvas.y += self._pitch

    def _column(self, text: str, *, right: int, width: int) -> None:
        size = self._canvas.fit_font_size(text, self._size, max_width=width)
        self._canvas.text_right(text, font_size=size, pad=self._width - right)

    def _localized(self, english: str, hebrew: str) -> str:
        return hebrew if self._rtl else english

    def _start(self, text: str, *, offset: int, width: int, direction: str | None = None) -> None:
        size = self._canvas.fit_font_size(text, self._size, max_width=width)
        if self._rtl:
            self._canvas.text_right(text, font_size=size, pad=offset, direction=direction)
        else:
            self._canvas.text_at(text, x=offset, font_size=size, direction=direction)

    def _item_line(self, quantity: str, name: str, price: str, total: str) -> None:
        price_width = round(self._width * 0.19)
        self._start(quantity, offset=self._margin, width=self._name_x - self._margin - self._gap)
        self._start(
            name,
            offset=self._name_x,
            width=self._price_right - price_width - self._name_x - self._gap,
        )
        self._column(
            price,
            right=self._width - self._price_right + price_width if self._rtl else self._price_right,
            width=price_width,
        )
        self._column(total, right=self._total_right, width=self._total_width)
        self._canvas.y += self._pitch

    def _line(self, label: str, amount: str = "", *, direction: str | None = None) -> None:
        width = self._width - 2 * self._margin
        self._start(
            label,
            offset=self._margin,
            width=width - (self._total_width + self._gap if amount else 0),
            direction=direction,
        )
        if amount:
            self._column(amount, right=self._total_right, width=self._total_width)
        self._canvas.y += self._pitch

    def _items(self) -> None:
        self._canvas.y += round(self._width * 0.06)
        self._item_line(
            self._localized("Qty", "כמות"),
            self._localized("Name", "פריט"),
            self._localized("Price", "מחיר"),
            self._localized("Total £", "סה״כ £"),
        )
        self._rule()
        for item in self._data.items:
            self._item_line(
                f"{item.quantity:.0f}", item.name, f"{item.unit_price:.2f}", f"{item.total:.2f}"
            )

    def _summary(self) -> None:
        self._rule()
        self._line(self._localized("Net Subtotal:", "סכום לפני מס:"), f"{self._data.subtotal:.2f}")
        self._rule()
        self._line(self._localized("Tax:", "מס:"))
        vat_percent = (Decimal(str(self._data.vat_rate)) * 100).normalize()
        self._line(
            self._localized(f"{vat_percent:f}% VAT", f"מע״מ {vat_percent:f}%"),
            f"{self._data.vat:.2f}",
        )
        self._rule()
        self._line(self._localized("Total to Pay:", "סך הכול לתשלום:"), f"{self._data.total:.2f}")
        self._rule()

    def _payment(self) -> None:
        self._line(self._localized("Received:", "התקבל:"))
        self._canvas.y += self._pitch
        self._line(self._data.payment_method or "", f"{self._checkout.cashless_tendered:.2f}")
        self._rule()
        self._line(
            self._localized(
                f"{self._data.payment_method} CARD", f"כרטיס {self._data.payment_method}"
            )
        )
        self._line(f"************{self._checkout.card_last_four}", direction="ltr")

    def _transaction(self) -> None:
        self._line(f"{self._data.date} {self._data.time}", direction="ltr")
        till = self._localized("Till:", "קופה:")
        cashier = self._localized("Cashier:", "קופאי:")
        self._line(f"{till} {self._data.checkout}    {cashier} {self._checkout.cashier}")
        self._line(f"{self._localized('Txn:', 'עסקה:')} {self._data.receipt_id}")
