"""Generate and render a bilingual VAT-inclusive grocery invoice."""

from __future__ import annotations

import random
from decimal import ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING, Literal

from PIL import Image, ImageDraw, ImageFont

from .canvas import Canvas
from .config import ReceiptConfig
from .grocery_vat_details import (
    GroceryVatBreakdown,
    GroceryVatDetails,
    GroceryVatItemDetails,
)
from .layout import Layout, Section
from .resources import language_dir

if TYPE_CHECKING:
    from .models import LineItem, ReceiptData

_CENT = Decimal("0.01")
_VAT_EXEMPT = "*"
_VAT_STANDARD = "A"

_MERCHANTS = {
    "english": (
        "Willow Pantry",
        "Green Basket Market",
        "Orchard Lane Grocers",
        "Cedar & Grain",
    ),
    "hebrew": ("מזווה הערבה", "סל ירוק", "מכולת דרך הפרדס", "ארז ודגן"),
}
_AREAS = ("Oakridge", "Fairhaven", "Maple Crossing", "Cedar Valley")
_STREETS = ("Orchard Lane", "Willow Road", "Market Street", "Garden Close")
_HEBREW_AREAS = ("אוקראידג׳", "פיירהייבן", "מייפל קרוסינג", "עמק הארזים")
_HEBREW_STREETS = ("רחוב הפרדס", "דרך הערבה", "רחוב השוק", "סמטת הגן")
_CASHIERS = ("SAM", "LEE", "ALEX", "MAYA", "NOAH", "RUTH")

# name, Hebrew name, pack, standard-rated, weighted, price range in cents
_PRODUCTS: tuple[tuple[str, str, str, bool, bool, int, int], ...] = (
    ("WORCESTER SAUCE", "רוטב ווסטר", "125ML", True, False, 1299, 2199),
    ("MILK CHOC BAR", "חטיף שוקולד חלב", "80GR", True, False, 899, 1799),
    ("SMOKED SAUSAGES", "נקניקיות מעושנות", "500GR", True, False, 2999, 4999),
    ("PEACH HALVES", "חצאי אפרסק", "400GR", True, False, 2499, 4299),
    ("MIXED BEANS", "שעועית מעורבת", "1KG", False, False, 1199, 2199),
    ("SUNFLOWER OIL", "שמן חמניות", "375ML", False, False, 1299, 2499),
    ("ENGLISH CUCUMBER", "מלפפון אנגלי", "1'S", False, False, 899, 1499),
    ("DARK CHOC BAR", "חטיף שוקולד מריר", "85GR", True, False, 1099, 1999),
    ("ALMOND CHOC BAR", "חטיף שוקולד שקדים", "80GR", True, False, 1199, 2099),
    ("RED GRAPES TUB", "ענבים אדומים", "TUB", False, False, 1999, 3499),
    ("LONG GRAIN RICE", "אורז ארוך", "500GR", False, False, 1099, 1899),
    ("SMOOTH PEANUT BTTR", "ממרח בוטנים חלק", "270GR", True, False, 1699, 2999),
    ("CARRIER BAG", "שקית נשיאה", "24L", True, False, 50, 150),
    ("BANANAS LOOSE", "בננות בתפזורת", "", False, True, 999, 1999),
    ("PLAIN YOGHURT", "יוגורט טבעי", "500GR", True, False, 1299, 2299),
    ("ROLLED OATS", "שיבולת שועל", "750GR", False, False, 1499, 2499),
    ("TOMATOES", "עגבניות", "1KG", False, True, 899, 1699),
    ("CHEDDAR CHEESE", "גבינת צ׳דר", "250GR", True, False, 2599, 4299),
    ("BROWN BREAD", "לחם מלא", "700GR", False, False, 1499, 2399),
    ("ORANGE JUICE", "מיץ תפוזים", "1L", True, False, 1899, 3299),
    ("POTATOES", "תפוחי אדמה", "2KG", False, False, 1999, 3299),
    ("COOKING SAUCE", "רוטב לבישול", "400GR", True, False, 1599, 2699),
    ("APPLES LOOSE", "תפוחים בתפזורת", "", False, True, 1299, 2299),
    ("PASTA SPIRALS", "פסטה מסולסלת", "500GR", False, False, 999, 1799),
)


def _money(cents: int) -> Decimal:
    return (Decimal(cents) / 100).quantize(_CENT)


def _derived_rng(seed: int, feature: str) -> random.Random:
    return random.Random(f"{seed}:grocery-vat:{feature}")


def build_data(config: ReceiptConfig, *, seed: int) -> ReceiptData:
    """Build a seeded transaction with VAT-inclusive zero and standard rates."""
    from .models import LineItem, ReceiptData

    merchant_rng = _derived_rng(seed, "merchant")
    basket_rng = _derived_rng(seed, "basket")
    address_rng = _derived_rng(seed, "address")
    clock_rng = _derived_rng(seed, "clock")
    identifier_rng = _derived_rng(seed, "identifiers")
    payment_rng = _derived_rng(seed, "payment")
    language: Literal["english", "hebrew"] = "hebrew" if config.language == "hebrew" else "english"

    merchant_index = merchant_rng.randrange(len(_MERCHANTS[language]))
    store = _MERCHANTS[language][merchant_index]
    address_index = address_rng.randrange(len(_AREAS))
    area = _HEBREW_AREAS[address_index] if language == "hebrew" else _AREAS[address_index]
    street = _HEBREW_STREETS[address_index] if language == "hebrew" else _STREETS[address_index]
    address = (
        f"{address_rng.randint(12, 240)} {street}\n{area}, 0000"
        if language == "english"
        else f"{area}\n{address_rng.randint(12, 240)} {street}"
    )
    year = clock_rng.choice((2025, 2026))
    month = clock_rng.randint(1, 12)
    day = clock_rng.randint(1, 28)
    date = f"{day:02d}/{month:02d}/{year}"
    hour, minute = clock_rng.randrange(8, 21), clock_rng.randrange(60)
    time = f"{hour:02d}:{minute:02d}"

    item_count = basket_rng.randint(config.min_items, config.max_items)
    products = basket_rng.sample(_PRODUCTS, k=min(item_count, len(_PRODUCTS)))
    if item_count > len(products):
        products.extend(basket_rng.choices(_PRODUCTS, k=item_count - len(products)))

    items: list[LineItem] = []
    item_details: list[GroceryVatItemDetails] = []
    tax_groups: dict[str, list[int]] = {_VAT_EXEMPT: [], _VAT_STANDARD: []}
    for index, (english_name, hebrew_name, pack, taxable, weighed, low, high) in enumerate(
        products
    ):
        tax_code = _VAT_STANDARD if taxable else _VAT_EXEMPT
        rng = _derived_rng(seed, f"item:{index}")
        price_per_unit_cents = rng.randint(low, high)
        if weighed:
            grams = rng.randint(250, 1750)
            quantity = grams / 1000
            total_cents = int(
                (Decimal(grams) * price_per_unit_cents / 1000).quantize(
                    Decimal("1"), rounding=ROUND_HALF_UP
                )
            )
        else:
            quantity = 1 if rng.random() < 0.72 else rng.randint(2, 4)
            total_cents = price_per_unit_cents * quantity
        amount = _money(total_cents)
        unit_price = _money(price_per_unit_cents)
        items.append(
            LineItem(
                code=f"{rng.randint(100000, 999999)}",
                name=english_name if language == "english" else hebrew_name,
                quantity=quantity,
                unit_price=float(unit_price),
                total=float(amount),
                weighed=weighed,
                weight_unit="kg" if weighed else None,
            )
        )
        item_details.append(
            GroceryVatItemDetails(
                pack_size=pack,
                tax_code=tax_code,
                weight_kg=quantity if weighed else None,
                price_per_kg=float(unit_price) if weighed else None,
            )
        )
        tax_groups[tax_code].append(total_cents)

    rate = Decimal(str(config.vat_rate))
    breakdown: list[GroceryVatBreakdown] = []
    net_total = Decimal(0)
    vat_total = Decimal(0)
    gross_total = Decimal(0)
    for tax_code in (_VAT_EXEMPT, _VAT_STANDARD):
        gross = _money(sum(tax_groups[tax_code]))
        if tax_code == _VAT_STANDARD:
            net = (gross / (1 + rate)).quantize(_CENT, rounding=ROUND_HALF_UP)
            vat = gross - net
            tax_rate = float(rate)
        else:
            net, vat, tax_rate = gross, Decimal(0), 0.0
        breakdown.append(
            GroceryVatBreakdown(
                tax_code=tax_code,
                rate=tax_rate,
                net=float(net),
                vat=float(vat),
                gross=float(gross),
            )
        )
        net_total += net
        vat_total += vat
        gross_total += gross

    slip = f"{identifier_rng.randint(1000, 9999)}"
    till = f"{identifier_rng.randint(1, 12):03d}"
    cashier_id = f"{identifier_rng.randint(100, 999)}"
    cashier = identifier_rng.choice(_CASHIERS)
    vat_number = f"00{identifier_rng.randrange(100_000_000):08d}"
    tender = payment_rng.choice(("CARD", "CASH"))
    cash_tendered = int((gross_total * 100).quantize(Decimal("1")))
    if tender == "CASH":
        cash_tendered = ((cash_tendered + 499) // 500) * 500
    change_cents = cash_tendered - int((gross_total * 100).quantize(Decimal("1")))
    domain_prefix = "".join(
        char for char in _MERCHANTS["english"][merchant_index].lower() if char.isalpha()
    )

    grocery_vat = GroceryVatDetails(
        vat_number=vat_number,
        slip_number=slip,
        till_number=till,
        cashier_id=cashier_id,
        cashier=cashier,
        tendered=float(_money(cash_tendered)),
        change=float(_money(change_cents)),
        item_details=tuple(item_details),
        vat_breakdown=tuple(breakdown),
    )
    return ReceiptData(
        store=store,
        date=date,
        receipt_id=slip,
        branch=till,
        checkout=till,
        phone=f"+27 11 555 {identifier_rng.randint(1000, 9999)}",
        fax="",
        address=address,
        email=f"hello@{domain_prefix}.example",
        domain=f"{domain_prefix}.example",
        items=tuple(items),
        subtotal=float(net_total),
        vat_rate=float(rate),
        vat=float(vat_total),
        total=float(gross_total),
        barcode=slip,
        time=time,
        payment_method=tender,
        grocery_vat=grocery_vat,
    )


class GroceryVatRenderer:
    """Render an English or Hebrew grocery invoice with an inclusive VAT table."""

    def __init__(self, data: ReceiptData, layout: Layout, canvas: Canvas) -> None:
        """Store the invoice and calculate paper-relative columns."""
        if data.grocery_vat is None:
            raise ValueError("a grocery VAT layout needs invoice details")
        self._data = data
        self._details: GroceryVatDetails = data.grocery_vat
        self._layout = layout
        self._canvas = canvas
        self._width = layout.width
        self._rtl = canvas.direction == "rtl"
        self._margin = round(self._width * 0.036)
        self._body = max(7, round(layout.text_size * 1.05))
        self._small = max(6, round(self._body * 0.9))
        self._pitch = max(15, round(self._width * 0.052), self._body + 2)

    def render(self) -> None:
        """Draw requested sections in order and size the page to its ink."""
        handlers = {
            Section.STORE: self._store,
            Section.DETAILS: self._details_block,
            Section.ITEMS: self._items,
            Section.SUMMARY: self._summary,
            Section.PAYMENT: self._payment,
            Section.FOOTER: self._footer,
        }
        for section in self._layout.sections:
            handler = handlers.get(section)
            if handler is not None:
                handler()
        planned_height = self._canvas.y
        self._canvas.crop_white_borders()
        self._canvas.pad_top(round(self._width * 0.20))
        self._canvas.pad_bottom(
            max(round(self._width * 0.055), planned_height - self._canvas.image.height)
        )

    def _text(
        self,
        value: str,
        *,
        size: int | None = None,
        bold: bool = False,
        direction: Literal["rtl", "ltr"] | None = None,
    ) -> None:
        font_size = self._canvas.fit_font_size(
            value,
            size or self._body,
            max_width=self._width - 2 * self._margin,
        )
        self._canvas.text(value, x_factor=2, font_size=font_size, bold=bold, direction=direction)

    def _row(
        self,
        left: str,
        right: str,
        *,
        size: int | None = None,
        strong: bool = False,
    ) -> None:
        font_size = size or self._body
        if strong:
            font_size = round(font_size * 1.28)
        left_width = round(self._width * 0.64)
        right_width = self._width - 2 * self._margin - left_width
        left_size = (
            self._canvas.fit_font_size(left, font_size, max_width=left_width) if left else font_size
        )
        right_size = (
            self._canvas.fit_font_size(right, font_size, max_width=right_width)
            if right
            else font_size
        )
        if self._rtl:
            if left:
                self._canvas.text_right(
                    left,
                    font_size=left_size,
                    pad=self._margin,
                )
            if right:
                self._canvas.text_at(
                    right,
                    x=self._margin,
                    font_size=right_size,
                    direction="ltr",
                )
        else:
            if left:
                self._canvas.text_at(
                    left,
                    x=self._margin,
                    font_size=left_size,
                    direction="ltr",
                )
            if right:
                self._canvas.text_right(
                    right,
                    font_size=right_size,
                    pad=self._margin,
                )
        self._canvas.y += self._pitch

    def _rule(self, *, double: bool = False) -> None:
        self._canvas.rule(font_size=self._small, pad=self._margin)
        self._canvas.y += self._pitch // 2
        if double:
            self._canvas.rule(font_size=self._small, pad=self._margin)
            self._canvas.y += self._pitch // 2

    def _store(self) -> None:
        title = self._data.store.upper()
        face = language_dir("hebrew") / "fonts/Heebo-ExtraBold.ttf"
        font = ImageFont.truetype(face, size=round(self._width * 0.085))
        left, top, right, bottom = font.getbbox(title)
        mark = Image.new("L", (right - left, bottom - top))
        ImageDraw.Draw(mark).text((-left, -top), title, fill=255, font=font)
        mark.thumbnail((self._width - 2 * self._margin, mark.height), Image.Resampling.LANCZOS)
        self._canvas.center_mask(mark)
        self._canvas.advance(round(self._pitch * 1.6))

    def _details_block(self) -> None:
        phone = "טל׳" if self._rtl else "Tel"
        vat = "מס׳ עוסק מורשה" if self._rtl else "VAT No"
        number = f"\u2066{self._data.phone}\u2069" if self._rtl else self._data.phone
        self._text(f"{phone} : {number}", size=self._body)
        self._canvas.y += self._pitch
        self._text(self._data.email, size=self._body, direction="ltr")
        self._canvas.y += self._pitch
        self._text(f"{vat} : {self._details.vat_number}")
        self._canvas.y += self._pitch
        label = "סניף" if self._rtl else "STORE BRANCH NO"
        self._row(f"{label}: {self._data.branch}", "")
        self._canvas.y += self._pitch // 2
        self._table_cell(
            "R", 0.18 if self._rtl else 0.74, self._body, right=self._rtl, direction="ltr"
        )
        self._canvas.y += self._pitch

    def _table_cell(
        self,
        value: str,
        anchor: float,
        size: int,
        *,
        right: bool,
        width: float = 0.18,
        bold: bool = False,
        direction: Literal["rtl", "ltr"] | None = None,
    ) -> None:
        if not value:
            return
        font_size = self._canvas.fit_font_size(value, size, max_width=round(self._width * width))
        if right:
            self._canvas.text_right(
                value,
                font_size=font_size,
                pad=round(self._width * (1 - anchor)),
                bold=bold,
                direction=direction,
            )
        else:
            self._canvas.text_at(
                value,
                x=round(self._width * anchor),
                font_size=font_size,
                direction="ltr",
                bold=bold,
            )

    def _items(self) -> None:
        self._canvas.y += self._pitch // 3
        for item, detail in zip(self._data.items, self._details.item_details, strict=True):
            name = item.name.upper()
            if not item.weighed and item.quantity > 1:
                quantity = f"{item.quantity:g}"
                name = f"{name} ({quantity} יח׳)" if self._rtl else f"{quantity} X {name}"
            amount = f"{item.total:.2f}"
            if item.weighed:
                self._table_cell(
                    name, 0.95 if self._rtl else 0.036, self._body, right=self._rtl, width=0.47
                )
                self._canvas.y += self._pitch
                name = (
                    f"{detail.weight_kg:.3f} ק״ג @ {detail.price_per_kg:.2f} R לק״ג"
                    if self._rtl
                    else f"{detail.weight_kg:.3f}kg @ {detail.price_per_kg:.2f} R /kg"
                )
            if self._rtl:
                self._table_cell(name, 0.95, self._body, right=True, width=0.47)
                self._table_cell(
                    detail.pack_size if not item.weighed else "",
                    0.47,
                    self._small,
                    right=True,
                    width=0.18,
                    direction="ltr",
                )
                self._table_cell(
                    amount,
                    0.24,
                    self._body,
                    right=True,
                    width=0.16,
                    direction="ltr",
                )
                self._table_cell(
                    detail.tax_code,
                    0.08,
                    self._small,
                    right=True,
                    width=0.05,
                    direction="ltr",
                )
            else:
                self._table_cell(
                    name,
                    0.066 if item.weighed else 0.036,
                    self._body,
                    right=False,
                    width=0.62 if item.weighed else 0.51,
                )
                if not item.weighed:
                    self._table_cell(detail.pack_size, 0.55, self._body, right=False, width=0.15)
                self._table_cell(amount, 0.89, self._body, right=True, width=0.18)
                self._table_cell(detail.tax_code, 0.94, self._small, right=False, width=0.05)
            self._canvas.y += self._pitch
        self._canvas.y += self._pitch // 2

    def _summary(self) -> None:
        item_count = len(self._data.items)
        label = f"TOTAL FOR {item_count} ITEMS" if not self._rtl else f"סה״כ {item_count} פריטים"
        if self._rtl:
            tender_label = "תשלום בכרטיס" if self._data.payment_method == "CARD" else "תשלום במזומן"
        else:
            tender_label = (
                "TENDERED CARD" if self._data.payment_method == "CARD" else "TENDERED CASH"
            )
        self._row(label, f"{self._data.total:.2f}")
        self._row(tender_label, f"{self._details.tendered:.2f}")
        self._canvas.y += self._pitch
        title = "חשבונית מס" if self._rtl else "TAX INVOICE"
        self._text(f"--------- {title} ---------")
        self._canvas.y += self._pitch
        self._vat_header()
        for group in self._details.vat_breakdown:
            self._vat_row(group)
        self._rule()

    def _vat_header(self) -> None:
        headers = (
            ("קוד", "שיעור", "לפני", "מע״מ", "כולל")
            if self._rtl
            else (" ", "VAT rate", "excl.", "TAX", "incl.")
        )
        positions = (0.94, 0.74, 0.54, 0.32, 0.15) if self._rtl else (0.94, 0.036, 0.29, 0.53, 0.76)
        for value, position in zip(headers, positions, strict=True):
            self._table_cell(
                value,
                position,
                self._small,
                right=self._rtl,
                width=0.18,
            )
        self._canvas.y += self._pitch

    def _vat_row(self, group: GroceryVatBreakdown) -> None:
        values = (
            group.tax_code,
            f"{group.rate * 100:.2f}%",
            f"{group.net:.2f}",
            f"{group.vat:.2f}",
            f"{group.gross:.2f}",
        )
        positions = (0.94, 0.74, 0.54, 0.32, 0.15) if self._rtl else (0.94, 0.036, 0.29, 0.53, 0.76)
        for value, position in zip(values, positions, strict=True):
            self._table_cell(
                value,
                position,
                self._small,
                right=self._rtl,
                width=0.18,
                direction="ltr" if self._rtl else None,
            )
        self._canvas.y += self._pitch

    def _payment(self) -> None:
        self._canvas.y += self._pitch // 3
        headings = (
            ("שובר", "קופה", "קופאי", "תאריך", "שעה")
            if self._rtl
            else ("SLIP", "TILL", "CASHIER", "DATE", "TIME")
        )
        values = (
            self._details.slip_number,
            self._details.till_number,
            self._details.cashier_id,
            self._data.date.replace("/", "."),
            self._data.time or "",
        )
        for entries, direction in ((headings, None), (values, "ltr")):
            for value, position in zip(entries, (0.036, 0.20, 0.35, 0.55, 0.80), strict=True):
                self._table_cell(
                    value,
                    1 - position if self._rtl else position,
                    self._small,
                    right=self._rtl,
                    width=0.22,
                    direction=direction,
                )
            self._canvas.y += self._pitch
        label = "שם קופאי" if self._rtl else "CASHIER NAME"
        self._row(f"{label}: {self._details.cashier}", "")
        if self._details.change > 0:
            self._row(
                "עודף:" if self._rtl else "CHANGE:",
                f"R{self._details.change:.2f}",
                size=self._small,
            )

    def _footer(self) -> None:
        for message in (
            "נא לשמור את השובר" if self._rtl else "Please Retain Slip",
            "תודה שקניתם אצלנו" if self._rtl else "Thank You For Shopping With Us!",
        ):
            self._text(message)
            self._canvas.y += self._pitch
        self._canvas.y += self._pitch // 2
        self._text(self._data.domain, size=self._small, direction="ltr")
