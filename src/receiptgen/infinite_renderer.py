"""Render randomized but transaction-aware infinite receipt compositions."""

from __future__ import annotations

from .canvas import Canvas
from .layout import InfiniteLayout, Section
from .models import LineItem, ReceiptData


class InfiniteRenderer:
    """Render receipt data using the sampled infinite layout styles.

    The renderer owns presentation only. All amounts, modifiers, and transaction
    details come from ``ReceiptData`` so the printed receipt agrees with JSON.
    """

    def __init__(self, data: ReceiptData, layout: InfiniteLayout, canvas: Canvas) -> None:
        """Store the transaction, reusable design, and drawing surface."""
        self._data = data
        self._layout = layout
        self._canvas = canvas
        self._width = layout.width
        self._rtl = layout.language == "hebrew"
        self._margin = max(8, round(self._width * 0.045))
        self._content_width = self._width - 2 * self._margin
        self._size = layout.text_size
        self._gap = {
            "tight": max(2, round(self._size * 0.2)),
            "regular": max(4, round(self._size * 0.45)),
            "airy": max(7, round(self._size * 0.8)),
        }[layout.spacing]
        self._currency = "₪" if self._rtl else "$"
        self._hebrew = {
            "sale": "מכירה",
            "subtotal": "סכום ביניים",
            "tax": "מע״מ",
            "total": "סה״כ",
            "payment": "תשלום",
            "change": "עודף",
            "balance": "יתרה לתשלום",
            "register": "קופה",
            "branch": "סניף",
            "receipt": "קבלה",
            "cashier": "קופאי",
            "qty": "כמות",
            "item": "פריט",
            "amount": "סכום",
            "unit": "יח׳",
            "weight": "ק״ג",
            "gratuity": "הצעת טיפ",
            "table": "שולחן",
            "server": "מלצר",
        }

    def render(self) -> None:
        """Draw selected sections in their sampled order and leave paper margins."""
        handlers = {
            Section.STORE: self._store,
            Section.DETAILS: self._details,
            Section.DOMAIN: self._domain,
            Section.RECEIPT_ID: self._receipt_id,
            Section.BRANCH: self._branch,
            Section.CHECKOUT: self._checkout,
            Section.DATE: self._date,
            Section.SEPARATOR: self._separator,
            Section.ITEMS: self._items,
            Section.SUMMARY: self._summary,
            Section.PAYMENT: self._payment,
            Section.FOOTER: self._footer,
            Section.BARCODE: self._barcode,
            Section.ORDER_NUMBER: self._order_number,
            Section.GRATUITY: self._gratuity,
        }
        self._canvas.y = self._margin
        for section in self._layout.sections:
            handler = handlers.get(section)
            if handler is not None:
                handler()
        self._canvas.crop_white_borders()
        self._canvas.pad_top(self._margin)
        self._canvas.pad_bottom(self._margin)

    def _advance(self, factor: float = 1.0) -> None:
        self._canvas.advance(round(self._gap * factor))

    def _space(self, factor: float = 1.0) -> None:
        self._canvas.y += round(self._gap * factor)

    def _fit(self, text: str, max_width: int, preferred: int | None = None) -> int:
        return self._canvas.fit_font_size(text, preferred or self._size, max_width=max_width)

    def _wrap(self, text: str, width: int, *, font_size: int | None = None) -> list[str]:
        """Wrap at measured glyph widths and split unusually long unbroken tokens."""
        size = font_size or self._size
        font = self._canvas._font(size)
        words = text.split()
        lines: list[str] = []
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if font.getlength(candidate) <= width:
                current = candidate
                continue
            if current:
                lines.append(current)
                current = ""
            if font.getlength(word) <= width:
                current = word
                continue
            segment = ""
            for character in word:
                candidate = f"{segment}{character}"
                if segment and font.getlength(candidate) > width:
                    lines.append(segment)
                    segment = character
                else:
                    segment = candidate
            current = segment
        if current:
            lines.append(current)
        return lines or [""]

    def _center(self, text: str, *, scale: float = 1.0) -> None:
        if not text:
            return
        size = self._fit(text, self._content_width, round(self._size * scale))
        for line in self._wrap(text, self._content_width, font_size=size):
            self._canvas.text(line, x_factor=2, font_size=size)
            self._advance()

    def _amount_text(self, amount: float) -> str:
        value = f"{amount:,.2f}"
        if self._rtl:
            return f"{value} {self._currency}"
        return f"{self._currency}{value}"

    def _rule(self) -> None:
        self._space(0.55)
        style = self._layout.rule_style
        if style == "solid":
            self._canvas.horizontal_rule(pad=self._margin, right_pad=self._margin)
        elif style == "double":
            self._canvas.horizontal_rule(pad=self._margin, right_pad=self._margin)
            self._canvas.advance(2)
            self._canvas.horizontal_rule(pad=self._margin, right_pad=self._margin)
        else:
            self._canvas.rule(font_size=self._size, pad=self._margin)
        self._advance(0.8)

    def _store(self) -> None:
        style = self._layout.header_style
        label = "קבלה" if self._rtl else "SALES RECEIPT"
        if self._data.restaurant is not None:
            label = "GUEST CHECK"
        if style == "classic":
            self._rule()
            self._center(self._data.store.upper(), scale=1.14)
            self._rule()
        elif style == "thermal":
            self._line(label)
            self._line(self._data.store)
        elif style == "produce":
            self._center(self._data.store.upper(), scale=1.18)
            market_label = "FRESH MARKET" if self._data.produce is not None else label
            self._center(market_label, scale=0.76)
            self._rule()
        elif style == "restaurant":
            self._rule()
            self._center(self._data.store, scale=1.3)
            if self._data.restaurant is not None:
                self._center("CHECK" if not self._rtl else "חשבון", scale=0.78)
            else:
                self._center("RECEIPT" if not self._rtl else "קבלה", scale=0.78)
        else:
            if self._data.order_number is not None:
                if self._rtl:
                    self._center(self._data.store)
                else:
                    self._line(self._data.store, direction="ltr")
            elif self._data.restaurant is not None:
                self._center(self._data.store, scale=1.2)
            elif self._rtl:
                self._center(self._data.store, scale=1.1)
            else:
                self._line(self._data.store, direction="ltr")
            self._rule()

    def _details(self) -> None:
        for line in self._data.address.splitlines():
            self._center(line, scale=0.86)
        if self._data.phone:
            label = "טל׳" if self._rtl else "Tel"
            self._center(f"{label} {self._data.phone}", scale=0.86)
        if self._data.produce is not None:
            self._center(self._data.produce.hours, scale=0.82)
            if self._data.produce.cashier:
                label = self._hebrew["cashier"] if self._rtl else "Cashier"
                self._center(f"{label}: {self._data.produce.cashier}", scale=0.82)
        if self._data.restaurant is not None:
            server = self._hebrew["server"] if self._rtl else "Server"
            table = self._hebrew["table"] if self._rtl else "Table"
            self._center(f"{server}: {self._data.restaurant.server}", scale=0.86)
            self._center(f"{table}: {self._data.restaurant.table}", scale=0.86)

    def _domain(self) -> None:
        self._center(self._data.domain, scale=0.86)

    def _receipt_id(self) -> None:
        if self._rtl:
            self._center(f"{self._hebrew['receipt']} {self._data.receipt_id}", scale=0.9)
        else:
            self._line(f"Receipt # {self._data.receipt_id}")

    def _branch(self) -> None:
        label = self._hebrew["branch"] if self._rtl else "Store"
        self._line(f"{label} # {self._data.branch}")

    def _checkout(self) -> None:
        label = self._hebrew["register"] if self._rtl else "Register"
        self._line(f"{label} {self._data.checkout}")

    def _date(self) -> None:
        parts = [self._data.date]
        if self._data.time:
            parts.append(self._data.time)
        self._line("  ".join(parts), direction="ltr" if self._rtl else None)

    def _separator(self) -> None:
        self._rule()

    def _line(self, text: str, *, direction: str | None = None) -> None:
        size = self._fit(text, self._content_width, round(self._size * 0.9))
        for line in self._wrap(text, self._content_width, font_size=size):
            if self._rtl and direction is None:
                self._canvas.text_right(line, font_size=size, pad=self._margin)
            else:
                self._canvas.text_at(line, x=self._margin, font_size=size, direction=direction)
            self._advance()

    def _columns(self) -> tuple[int, int, int]:
        gap = max(4, round(self._width * 0.018))
        value_width = max(round(self._width * 0.2), self._size * 4)
        quantity_width = max(round(self._width * 0.13), self._size * 2)
        name_width = max(1, self._content_width - value_width - quantity_width - 2 * gap)
        return quantity_width, name_width, value_width

    def _column_row(self, quantity: str, name: str, amount: str) -> None:
        quantity_width, name_width, amount_width = self._columns()
        gap = max(4, round(self._width * 0.018))
        size = self._size
        quantity_size = self._fit(quantity, quantity_width, size)
        amount_size = self._fit(amount, amount_width, size)
        if self._rtl:
            if amount:
                self._canvas.text_at(amount, x=self._margin, font_size=amount_size, direction="ltr")
            if quantity:
                self._canvas.text_right(quantity, font_size=quantity_size, pad=self._margin)
            for line in self._wrap(name, name_width):
                self._canvas.text_right(
                    line, font_size=size, pad=self._margin + quantity_width + gap
                )
                self._advance(0.42)
        else:
            if amount:
                self._canvas.text_right(amount, font_size=amount_size, pad=self._margin)
            if quantity:
                self._canvas.text_at(quantity, x=self._margin, font_size=quantity_size)
            for line in self._wrap(name, name_width):
                self._canvas.text_at(line, x=self._margin + quantity_width + gap, font_size=size)
                self._advance(0.42)

    def _item_columns(self) -> None:
        headers = (
            (
                self._hebrew["qty"],
                self._hebrew["item"],
                self._hebrew["amount"],
            )
            if self._rtl
            else ("QTY", "ITEM", "AMOUNT")
        )
        self._column_row(*headers)
        self._rule()
        for item in self._data.items:
            self._item_column(item)

    def _item_column(self, item: LineItem) -> None:
        quantity = self._display_quantity(item)
        self._column_row(quantity, item.name, self._amount_text(item.total))
        detail = self._quantity_detail(item)
        if detail:
            self._line(detail, direction="ltr")
        for modifier in item.modifiers:
            label = f"  + {modifier.name}" if not self._rtl else f"+ {modifier.name}"
            amount = "" if modifier.total is None else self._amount_text(modifier.total)
            self._column_row("", label, amount)

    def _item_thermal(self) -> None:
        for item in self._data.items:
            self._amount_line(item.name, self._amount_text(item.total), bold_name=False)
            detail = self._quantity_detail(item)
            if detail:
                self._line(detail, direction="ltr" if self._rtl else None)
            self._modifier_lines(item)
            self._space(0.25)

    def _item_produce(self) -> None:
        self._space(0.4)
        for item in self._data.items:
            self._amount_line(item.name.upper(), self._amount_text(item.total), bold_name=True)
            detail = self._quantity_detail(item)
            if detail:
                self._line(detail, direction="ltr")
            self._modifier_lines(item)

    def _item_fast_food(self) -> None:
        headers = (self._hebrew["qty"], self._hebrew["item"], self._hebrew["amount"])
        if not self._rtl:
            headers = ("QTY", "ITEM", "TOTAL")
        self._column_row(*headers)
        self._rule()
        for item in self._data.items:
            quantity = self._display_quantity(item)
            amount = f"{item.total:,.2f}"
            self._column_row(quantity, item.name, amount)
            detail = self._quantity_detail(item)
            if detail:
                self._line(detail, direction="ltr")
            for modifier in item.modifiers:
                modifier_amount = "" if modifier.total is None else f"{modifier.total:,.2f}"
                self._column_row("", f"  + {modifier.name}", modifier_amount)

    def _item_restaurant(self) -> None:
        for item in self._data.items:
            self._amount_line(item.name, self._amount_text(item.total))
            detail = self._quantity_detail(item)
            if detail:
                self._line(detail, direction="ltr")
            self._modifier_lines(item)

    def _display_quantity(self, item: LineItem) -> str:
        """Keep up to three decimals of measured quantity in one column."""
        if not item.weighed:
            return f"{item.quantity:g}"
        return f"{item.quantity:.3f}".rstrip("0").rstrip(".")

    def _quantity_detail(self, item: LineItem) -> str:
        if item.weighed:
            unit = "lb" if item.weight_unit == "lb" or not self._rtl else "kg"
            price = item.weighed_price if item.weighed_price is not None else item.unit_price
            quantity = f"{item.quantity:.3f}".rstrip("0").rstrip(".")
            return f"{quantity} {unit} @ {self._currency}{price:.2f}/{unit}"
        if item.quantity != 1:
            label = self._hebrew["unit"] if self._rtl else "ea"
            return f"{item.quantity:g} {label} @ {self._currency}{item.unit_price:.2f}"
        return ""

    def _modifier_lines(self, item: LineItem) -> None:
        for modifier in item.modifiers:
            amount = "" if modifier.total is None else self._amount_text(modifier.total)
            self._amount_line(f"  + {modifier.name}", amount, bold_name=False)

    def _items(self) -> None:
        style = self._layout.items_style
        if style in {"legacy", "classic"}:
            self._item_columns()
        elif style == "thermal":
            self._item_thermal()
        elif style == "produce":
            self._item_produce()
        elif style == "fast_food":
            self._item_fast_food()
        else:
            self._item_restaurant()

    def _amount_line(self, label: str, amount: str, *, bold_name: bool = False) -> None:
        amount_width = max(round(self._width * 0.24), self._size * 4)
        label_width = max(1, self._content_width - amount_width - max(4, self._size // 2))
        label_size = self._fit(label, label_width, self._size)
        labels = self._wrap(label, label_width, font_size=label_size)
        for index, line in enumerate(labels):
            if self._rtl:
                self._canvas.text_right(
                    line,
                    font_size=label_size,
                    pad=self._margin,
                    fill=0 if bold_name else None,
                )
            else:
                self._canvas.text_at(
                    line,
                    x=self._margin,
                    font_size=label_size,
                    fill=0 if bold_name else None,
                )
            if index == 0 and amount:
                if self._rtl:
                    self._canvas.text_at(
                        amount,
                        x=self._margin,
                        font_size=self._fit(amount, amount_width, self._size),
                        direction="ltr",
                    )
                else:
                    self._canvas.text_right(
                        amount,
                        font_size=self._fit(amount, amount_width, self._size),
                        pad=self._margin,
                    )
            self._advance(0.55)

    def _summary(self) -> None:
        style = self._layout.totals_style
        self._rule()
        upper = style in {"produce", "fast_food"}
        label = self._hebrew["subtotal"] if self._rtl else "SUBTOTAL" if upper else "Subtotal"
        self._amount_line(label, self._amount_text(self._data.subtotal))
        if self._data.vat:
            tax_label = self._hebrew["tax"] if self._rtl else "TAX" if upper else "Tax"
            self._amount_line(tax_label, self._amount_text(self._data.vat))
        total_label = self._hebrew["total"] if self._rtl else "TOTAL" if upper else "Total"
        if style in {"fast_food", "restaurant"}:
            self._space(0.4)
            self._rule()
        self._amount_line(total_label, self._amount_text(self._data.total), bold_name=True)
        if style in {"classic", "thermal", "produce"}:
            self._rule()

    def _payment(self) -> None:
        if self._data.produce is not None:
            tender = self._amount_text(self._data.produce.cash_tendered)
            change = self._amount_text(self._data.produce.change)
            label = (
                self._hebrew["payment"] if self._rtl else (self._data.payment_method or "Tender")
            )
            self._amount_line(label, tender, bold_name=True)
            self._amount_line(self._hebrew["change"] if self._rtl else "Change", change)
            self._line(f"Items: {self._data.produce.item_count}")
            return
        if self._data.restaurant is not None:
            label = self._hebrew["balance"] if self._rtl else "Balance due"
            self._amount_line(label, self._amount_text(self._data.total), bold_name=True)
            return
        if self._data.payment_method is not None:
            payment = self._data.payment_method
            hebrew_payments = {
                "CASH": "מזומן",
                "VISA": "ויזה",
                "MASTERCARD": "מאסטרקארד",
                "AMEX": "אמריקן אקספרס",
                "DEBIT": "חיוב",
            }
            label = hebrew_payments.get(payment, payment) if self._rtl else payment
            self._amount_line(label, self._amount_text(self._data.total))

    def _gratuity(self) -> None:
        if self._data.restaurant is None:
            return
        self._rule()
        title = self._hebrew["gratuity"] if self._rtl else "Suggested gratuity"
        self._center(title, scale=0.9)
        for suggestion in self._data.restaurant.suggested_gratuity:
            self._amount_line(
                f"{suggestion.rate}% {('טיפ' if self._rtl else 'tip')}",
                self._amount_text(suggestion.tip),
            )
            total_label = "סה״כ עם טיפ" if self._rtl else "Total with tip"
            self._amount_line(total_label, self._amount_text(suggestion.total))

    def _order_number(self) -> None:
        if self._data.order_number is None:
            return
        label = (
            f"מספר איסוף {self._data.order_number}"
            if self._rtl
            else f"PICKUP #{self._data.order_number}"
        )
        self._rule()
        self._center(label, scale=1.35)
        self._rule()

    def _barcode(self) -> None:
        self._space()
        self._canvas.barcode(
            self._data.barcode, width=round(self._width * 0.76), font_path=self._canvas.font_path
        )
        self._advance()

    def _footer(self) -> None:
        self._rule()
        self._center("תודה ולהתראות" if self._rtl else "Thank you")
        if self._layout.header_style == "produce":
            self._center(self._data.store.upper(), scale=0.9)
