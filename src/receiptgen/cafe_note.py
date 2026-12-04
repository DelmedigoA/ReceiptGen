"""Generate and render a bilingual French café note."""

from __future__ import annotations

import random
from decimal import ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING, Literal

from PIL import Image, ImageDraw, ImageFont
from pydantic import BaseModel, ConfigDict, Field

from .canvas import Canvas
from .config import ReceiptConfig
from .identifiers import random_barcode, random_product_code, random_receipt_id
from .layout import Layout, Section
from .resources import language_dir

if TYPE_CHECKING:
    from .models import ReceiptData


class CafeNoteDetails(BaseModel):
    """Fields unique to the French café note format."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    register_number: int = Field(ge=1, le=4)
    currency: Literal["EUR"] = "EUR"
    service_included: bool = True
    prices_include_tax: Literal[True] = True


_MENU: tuple[tuple[str, str, int, int], ...] = (
    ("SPARKLING WATER", "מים מוגזים", 360, 520),
    ("LEMONADE", "לימונדה", 390, 560),
    ("APPLE JUICE", "מיץ תפוחים", 420, 590),
    ("ESPRESSO", "אספרסו", 220, 360),
    ("COFFEE WITH MILK", "קפה עם חלב", 310, 450),
    ("BLACK TEA", "תה שחור", 280, 410),
    ("HOT CHOCOLATE", "שוקו חם", 420, 620),
    ("ALMOND CROISSANT", "קרואסון שקדים", 440, 680),
    ("LEMON TART", "טארט לימון", 480, 720),
)


def _rng(seed: int, component: str) -> random.Random:
    """Create a stable stream that is independent of other café fields."""
    return random.Random(f"{seed}:cafe-note:{component}")


def build_data(config: ReceiptConfig, *, seed: int) -> ReceiptData:
    """Build a fictional French café transaction with tax-inclusive menu prices."""
    from .models import LineItem, ReceiptData

    identity_rng = _rng(seed, "identity")
    basket_rng = _rng(seed, "basket")
    transaction_rng = _rng(seed, "transaction")
    hebrew = config.language == "hebrew"

    count = basket_rng.randint(config.min_items, config.max_items)
    selected = basket_rng.sample(_MENU, k=min(count, len(_MENU)))
    while len(selected) < count:
        selected.append(basket_rng.choice(_MENU))

    items: list[LineItem] = []
    for name_en, name_he, lower_cents, upper_cents in selected:
        item_quantity = basket_rng.choices((1, 2), weights=(9, 1), k=1)[0]
        unit_cents = basket_rng.randrange(lower_cents, upper_cents + 1, 10)
        unit_amount = Decimal(unit_cents) / 100
        total_amount = unit_amount * item_quantity
        items.append(
            LineItem(
                code=random_product_code(basket_rng),
                name=name_he if hebrew else name_en,
                quantity=item_quantity,
                unit_price=float(unit_amount),
                total=float(total_amount),
                weighed=False,
            )
        )

    gross = sum((Decimal(str(item.total)) for item in items), Decimal(0))
    rate = Decimal(str(config.vat_rate))
    tax = (gross * rate / (Decimal(1) + rate)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    net = gross - tax

    year = transaction_rng.randint(2019, 2025)
    month = transaction_rng.randint(1, 12)
    day = transaction_rng.randint(1, 28)
    date = f"{day:02d}-{month:02d}-{year}"
    time = f"{transaction_rng.randint(8, 21):02d}:{transaction_rng.randrange(60):02d}"
    note_number = random_receipt_id(transaction_rng)
    register = identity_rng.randint(1, 4)
    phone = (
        "04 00 "
        f"{identity_rng.randrange(10, 100):02d} "
        f"{identity_rng.randrange(10, 100):02d} "
        f"{identity_rng.randrange(10, 100):02d}"
    )
    domain = "bellerive.example"

    return ReceiptData(
        store="בל ריב" if hebrew else "BELLE RIVE",
        date=date,
        receipt_id=note_number,
        branch="LYON",
        checkout=str(register),
        phone=phone,
        fax=phone,
        address=("רחוב האורנים 18\nליון 69002" if hebrew else "18, rue des Ormes\n69002 Lyon"),  # noqa: RUF001
        email=f"bonjour@{domain}",
        domain=domain,
        items=tuple(items),
        subtotal=float(net),
        vat_rate=float(rate),
        vat=float(tax),
        total=float(gross),
        barcode=random_barcode(transaction_rng),
        time=time,
        cafe_note=CafeNoteDetails(register_number=register),
    )


class CafeNoteRenderer:
    """Typeset the note with a spacious wordmark and compact café rows."""

    def __init__(self, data: ReceiptData, layout: Layout, canvas: Canvas) -> None:
        """Keep transaction values and derive dimensions from the paper width."""
        if data.cafe_note is None:
            raise ValueError("a café-note layout needs café-note details")
        self._data = data
        self._details = data.cafe_note
        self._layout = layout
        self._canvas = canvas
        self._width = layout.width
        self._margin = round(self._width * 0.045)
        self._pitch = max(round(self._width * 0.044), round(layout.text_size * 1.18))
        self._body_size = max(10, round(layout.text_size * 1.12))
        self._rtl = canvas.direction == "rtl"

    def render(self) -> None:
        """Draw the selected sections, then trim and pad the paper."""
        handlers = {
            Section.STORE: self._store,
            Section.DETAILS: self._details_block,
            Section.ITEMS: self._items,
            Section.SUMMARY: self._summary,
            Section.FOOTER: self._footer,
        }
        for section in self._layout.sections:
            handler = handlers.get(section)
            if handler is not None:
                handler()
        self._canvas.crop_white_borders()
        self._canvas.pad_top(round(self._width * 0.08))
        self._canvas.pad_bottom(round(self._width * 0.06))

    def _size(self, text: str, preferred: int, available: int | None = None) -> int:
        return self._canvas.fit_font_size(
            text,
            preferred,
            max_width=self._width - 2 * self._margin if available is None else available,
        )

    def _center(self, text: str, *, size: int | None = None, gap: float = 1.0) -> None:
        font_size = self._size(text, size or self._body_size)
        self._canvas.text(text, x_factor=2, font_size=font_size)
        self._advance_line(text, font_size, gap=gap)

    def _advance_line(
        self,
        text: str,
        font_size: int,
        *,
        gap: float = 1.0,
        direction: str | None = None,
    ) -> None:
        font = ImageFont.truetype(str(self._canvas.font_path), font_size)
        line_direction = direction or self._canvas.direction
        bounds = font.getbbox(text, direction=line_direction)
        line_height = max(1, bounds[3] - bounds[1])
        target_pitch = round(self._pitch * gap)
        self._canvas.advance(max(0, target_pitch - line_height))

    def _left(self, text: str, *, size: int | None = None) -> None:
        font_size = self._size(text, size or self._body_size, self._width - 2 * self._margin)
        self._canvas.text_at(
            text,
            x=self._margin,
            font_size=font_size,
            direction="ltr" if self._rtl else None,
        )

    def _right(self, text: str, *, size: int | None = None) -> None:
        font_size = self._size(text, size or self._body_size, self._width - 2 * self._margin)
        self._canvas.text_right(text, font_size=font_size, pad=self._margin)

    def _wordmark(self) -> None:
        title = self._data.store if self._rtl else "Belle Rive"
        font_size = round(self._width * 0.096)
        wordmark_font = language_dir("hebrew") / "fonts/DavidLibre-Regular.ttf"
        font = ImageFont.truetype(str(wordmark_font), font_size)
        bounds = font.getbbox(title, direction=self._canvas.direction)
        title_image = Image.new("L", (bounds[2] - bounds[0], bounds[3] - bounds[1]))
        ImageDraw.Draw(title_image).text(
            (-bounds[0], -bounds[1]),
            title,
            font=font,
            fill=255,
            direction=self._canvas.direction,
        )
        shear = 0.14 if self._rtl else -0.14
        slanted_width = title_image.width + round(title_image.height * abs(shear))
        slanted = title_image.transform(
            (slanted_width, title_image.height),
            Image.Transform.AFFINE,
            (1, shear, -min(0, round(shear * title_image.height)), 0, 1, 0),
            resample=Image.Resampling.BICUBIC,
        )
        mark = Image.new("L", (slanted.width, slanted.height + 11))
        mark.paste(slanted, (0, 0))
        start = round(mark.width * 0.08)
        end = round(mark.width * 0.94)
        if self._rtl:
            path = [(end, mark.height - 5), (end - 12, mark.height), (end - 20, mark.height - 3)]
            path.extend(
                (round(end - (end - start) * step / 5), mark.height - 2 - int(3 * step / 5))
                for step in range(1, 6)
            )
        else:
            path = [
                (start, mark.height - 4),
                (start + 10, mark.height),
                (start + 20, mark.height - 3),
            ]
            path.extend(
                (round(start + (end - start) * step / 5), mark.height - 2 - int(3 * step / 5))
                for step in range(1, 6)
            )
        ImageDraw.Draw(mark).line(
            path,
            fill=255,
            width=max(1, round(self._width * 0.002)),
        )
        max_width = self._width - self._margin * 2
        if mark.width > max_width:
            mark = mark.resize((max_width, mark.height), Image.Resampling.LANCZOS)
        self._canvas.center_mask(mark)
        self._canvas.advance(round(self._width * 0.055))
        self._center("CAFE DE LYON" if not self._rtl else "בית קפה בליון", size=self._body_size)

    def _store(self) -> None:
        self._wordmark()

    def _details_block(self) -> None:
        for line in self._data.address.splitlines():
            self._center(line, gap=0.82)
        phone = f"\u200e{self._data.phone}\u200e" if self._rtl else self._data.phone
        self._center(phone, gap=1.45)
        if self._rtl:
            note = f"הזמנה {self._data.receipt_id}"
            register = f"קופה {self._details.register_number}"
            last = f"{self._data.date} {self._data.time or ''}"
            self._columns(note, register, last)
        else:
            self._columns(
                f"#{self._data.receipt_id}",
                f"Caisse {self._details.register_number}",
                f"{self._data.date} {self._data.time}",
            )
        self._canvas.y += round(self._width * 0.035)

    def _columns(self, first: str, middle: str, last: str) -> None:
        line_y = self._canvas.y
        size = self._size(first, self._body_size, round(self._width * 0.34))
        if self._rtl:
            self._right(first, size=size)
            self._canvas.y = line_y
            self._center(middle, size=size, gap=0)
            self._canvas.y = line_y
            self._left(last, size=size)
        else:
            self._left(first, size=size)
            self._canvas.y = line_y
            self._center(middle, size=size, gap=0)
            self._canvas.y = line_y
            self._right(last, size=size)
        self._canvas.y = line_y
        self._advance_line(last, size, direction="ltr")

    def _items(self) -> None:
        self._canvas.y += round(self._width * 0.035)
        self._center("חֶשְׁבּוֹן" if self._rtl else "N O T E", size=round(self._body_size * 1.12))
        self._canvas.y += round(self._width * 0.018)
        for item in self._data.items:
            quantity = f"{item.quantity:g}"
            label = f"{quantity}  {item.name}"
            unit_price = self._money(item.unit_price)
            amount = f"*{self._money(item.total)}"
            if self._rtl:
                self._right(label, size=self._body_size)
                self._unit_price(unit_price)
                self._left(amount, size=self._body_size)
            else:
                self._left(label, size=self._body_size)
                self._unit_price(unit_price)
                self._right(amount, size=self._body_size)
            self._advance_line(amount, self._body_size, direction="ltr")
        self._canvas.y += round(self._width * 0.055)

    def _summary(self) -> None:
        label = "סה״כ אירו" if self._rtl else "TOTAL EURO"
        amount = f"*{self._money(self._data.total)}"
        size = round(self._body_size * 1.85)
        if self._rtl:
            self._right(label, size=round(self._body_size * 1.35))
            self._left(amount, size=size)
        else:
            self._left(label, size=round(self._body_size * 1.35))
            self._right(amount, size=size)
        self._advance_line(amount, size, direction="ltr")
        self._canvas.y += round(self._width * 0.035)

        tax_rate = f"{self._data.vat_rate * 100:g}%"
        labels = (
            (
                (f"לפני מע״מ {tax_rate}", self._data.subtotal),
                (f"מע״מ {tax_rate}", self._data.vat),
                (f"כולל מע״מ {tax_rate}", self._data.total),
            )
            if self._rtl
            else (
                (f"EXCL. TVA {tax_rate}", self._data.subtotal),
                (f"DONT TVA {tax_rate}", self._data.vat),
                (f"TOTAL TTC {tax_rate}", self._data.total),
            )
        )
        for row_label, value in labels:
            self._amount_row(row_label, value)

    def _amount_row(self, label: str, value: float) -> None:
        amount = f"*{self._money(value)}"
        if self._rtl:
            self._right(label)
            self._left(amount)
        else:
            self._left(label)
            self._right(amount)
        self._advance_line(amount, self._body_size, direction="ltr")

    def _unit_price(self, value: str) -> None:
        """Print the unit-price column between the item and its line total."""
        font_size = self._size(value, self._body_size, round(self._width * 0.18))
        right_edge = round(self._width * (0.34 if self._rtl else 0.75))
        self._canvas.text_right(value, font_size=font_size, pad=self._width - right_edge)

    def _footer(self) -> None:
        self._canvas.y += round(self._width * 0.075)
        self._center(
            "השירות כלול" if self._rtl else "SERVICE COMPRIS",
            size=round(self._body_size * 1.05),
        )
        self._center("מחיר נטו" if self._rtl else "PRIX NET", size=round(self._body_size * 1.05))
        self._center(
            "תודה על ביקורך" if self._rtl else "MERCI DE VOTRE VISITE",
            size=round(self._body_size * 1.05),
        )

    @staticmethod
    def _money(amount: float) -> str:
        """Format a euro amount with French decimal punctuation."""
        cents = int((Decimal(str(amount)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        return f"{cents // 100},{cents % 100:02d}"
