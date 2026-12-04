"""Typeset the warehouse-club receipt."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from ..layout import Layout, Section
from ..models import ReceiptData
from ..rendering.canvas import Canvas


def _text_mask(text: str, font_path: Path, size: int, *, width: int | None = None) -> Image.Image:
    """Render ``text`` to an ink mask, optionally rescaled to ``width``."""
    font = ImageFont.truetype(str(font_path), size=size)
    left, top, right, bottom = font.getbbox(text)
    mask = Image.new("L", (max(1, right - left), max(1, bottom - top)))
    ImageDraw.Draw(mask).text((-left, -top), text, fill=255, font=font)
    if width is not None and mask.width != width:
        height = max(1, round(mask.height * width / mask.width))
        mask = mask.resize((width, height), Image.Resampling.LANCZOS)
    return mask


def _sheared(mask: Image.Image, amount: float) -> Image.Image:
    """Lean a wordmark to the right without changing its weight."""
    width, height = mask.size
    shifted = Image.new("L", (width + round(height * amount), height))
    for y in range(height):
        offset = round((height - y) * amount)
        shifted.paste(mask.crop((0, y, width, y + 1)), (offset, y))
    return shifted


def _tracked_mask(text: str, font_path: Path, size: int, tracking: int) -> Image.Image:
    """Render letter-spaced text for the receipt's closing lines."""
    font = ImageFont.truetype(str(font_path), size=size)
    _left, top, _right, bottom = font.getbbox(text)
    widths = [font.getlength(char) for char in text]
    total = max(1, int(sum(widths) + tracking * max(0, len(text) - 1)))
    mask = Image.new("L", (total, max(1, bottom - top)))
    draw = ImageDraw.Draw(mask)
    x = 0.0
    for char, advance in zip(text, widths, strict=True):
        draw.text((x, -top), char, font=font, fill=255)
        x += advance + tracking
    return mask


class WarehouseRenderer:
    """Flow a club wordmark, dense item table, and register closeout."""

    def __init__(self, data: ReceiptData, layout: Layout, canvas: Canvas) -> None:
        """Store the receipt and derive print metrics from the paper width."""
        if data.warehouse is None:
            raise ValueError("a warehouse receipt needs club checkout data")
        self._data = data
        self._checkout = data.warehouse
        self._layout = layout
        self._canvas = canvas
        self._width = layout.width
        self._margin = round(self._width * 0.050)
        self._type_size = layout.text_size
        self._pitch = max(round(self._width * 0.065), round(self._type_size * 1.50))
        self._small_pitch = max(round(self._width * 0.0575), round(self._type_size * 1.32))
        self._code_x = self._margin + round(self._width * 0.100)
        self._name_x = self._margin + round(self._width * 0.215)
        self._detail_x = self._margin + round(self._width * 0.095)
        self._price_pad = self._margin + round(self._width * 0.035)
        self._flag_pad = round(self._width * 0.024)
        self._price_column = round(self._width * 0.155)
        self._price_left = self._width - self._price_pad - self._price_column
        self._column_gap = round(self._width * 0.012)
        self._summary_indent = self._code_x + round(self._width * 0.020)

    def render(self) -> None:
        """Render the chosen sections and fit the paper height to the print."""
        handlers = {
            Section.STORE: self._store,
            Section.DETAILS: self._details,
            Section.ITEMS: self._items,
            Section.SUMMARY: self._summary,
            Section.RECEIPT_ID: self._closeout,
            Section.FOOTER: self._footer,
        }
        for section in self._layout.sections:
            handler = handlers.get(section)
            if handler is not None:
                handler()
        self._canvas.crop_white_borders()
        self._canvas.pad_top(round(self._width * 0.105))
        self._canvas.pad_bottom(round(self._width * 0.195))

    def _store(self) -> None:
        """Draw the original two-line club wordmark and its rules."""
        big, _, subtitle = self._data.store.partition(" ")
        heavy = self._canvas.font_path
        big_mask = _sheared(
            _text_mask(big, heavy, round(self._width * 0.190), width=round(self._width * 0.56)),
            0.09,
        )
        sub_mask = _sheared(
            _text_mask(
                subtitle, heavy, round(self._width * 0.064), width=round(self._width * 0.41)
            ),
            0.07,
        )
        rule_width = round(self._width * 0.53)
        gap = max(1, round(self._width * 0.010))
        header_width = max(big_mask.width, sub_mask.width, rule_width)
        header_height = big_mask.height + 2 + gap + sub_mask.height + gap + 2
        header = Image.new("L", (header_width, header_height))
        draw = ImageDraw.Draw(header)
        big_x = (header_width - big_mask.width) // 2
        header.paste(big_mask, (big_x, 0))
        rule_y = big_mask.height + 2
        rule_x = (header_width - rule_width) // 2
        draw.line((rule_x, rule_y, rule_x + rule_width, rule_y), fill=255)
        draw.line((rule_x, rule_y + 2, rule_x + rule_width, rule_y + 2), fill=255)
        sub_y = rule_y + gap
        header.paste(sub_mask, ((header_width - sub_mask.width) // 2, sub_y))
        bottom_y = sub_y + sub_mask.height + gap
        draw.line((rule_x, bottom_y, rule_x + rule_width, bottom_y), fill=255)
        self._canvas.center_mask(header)
        self._canvas.y += header.height + round(self._width * 0.030)

    def _details(self) -> None:
        """Draw the warehouse number and two centered address lines."""
        city = self._data.address.splitlines()[-1].split(",")[0]
        self._center(f"{city} #{self._data.branch}")
        for line in self._data.address.splitlines():
            self._center(line)
        self._canvas.y += round(self._width * 0.026)

    def _center(self, text: str, *, size: int | None = None) -> None:
        """Draw one centered line and advance a full row."""
        font_size = size or self._type_size
        font_size = self._canvas.fit_font_size(
            text, font_size, max_width=self._width - 2 * self._margin
        )
        self._canvas.text(text, x_factor=2, font_size=font_size)
        self._canvas.y += self._small_pitch

    def _row(self, flag: str, text: str, amount: str, *, tax: str) -> None:
        """Draw one item row with its left and right tax flags."""
        flag_size = self._canvas.fit_font_size(flag, self._type_size, max_width=self._margin)
        self._canvas.text_at(flag, x=self._margin, font_size=flag_size)
        available = self._price_left - self._name_x - self._column_gap
        name_size = self._canvas.fit_font_size(text, self._type_size, max_width=available)
        self._canvas.text_at(text, x=self._name_x, font_size=name_size)
        amount_size = self._canvas.fit_font_size(
            amount, self._type_size, max_width=self._width // 4
        )
        self._canvas.text_right(amount, font_size=amount_size, pad=self._price_pad)
        tax_size = self._canvas.fit_font_size(tax, self._type_size, max_width=self._margin)
        self._canvas.text_right(tax, font_size=tax_size, pad=self._flag_pad)
        self._canvas.y += self._pitch

    def _items(self) -> None:
        """Draw the member line, item rows, and quantity detail rows."""
        member = f"2X Member {self._checkout.member_number}"
        available = self._price_left - self._margin - self._column_gap
        member_size = self._canvas.fit_font_size(member, self._type_size, max_width=available)
        self._canvas.text_at(member, x=self._margin, font_size=member_size)
        member_amount = f"{self._checkout.member_line_total:.2f}"
        self._canvas.text_right(member_amount, font_size=self._type_size, pad=self._price_pad)
        self._canvas.text_right("E", font_size=self._type_size, pad=self._flag_pad)
        self._canvas.y += self._pitch
        for item in self._data.items:
            if item.tax_class is None:
                raise ValueError("warehouse items need a tax class")
            self._row(
                item.tax_class,
                f"{item.code} {item.name}",
                f"{item.total:.2f}",
                tax=item.tax_class,
            )
            if item.quantity != 1:
                quantity = f"{item.quantity:.0f} @ {item.unit_price:.2f}"
                size = self._canvas.fit_font_size(
                    quantity,
                    round(self._type_size * 0.94),
                    max_width=self._width - self._detail_x - self._price_pad,
                )
                self._canvas.text_at(quantity, x=self._detail_x, font_size=size)
                self._canvas.y += self._pitch
        self._canvas.y += round(self._width * 0.012)

    def _amount(self, label: str, value: str, *, indent: int, strong: bool = False) -> None:
        """Draw one label and right-aligned amount on the same row."""
        size = round(self._type_size * 1.02) if strong else self._type_size
        available = self._price_left - indent - self._column_gap
        label_size = self._canvas.fit_font_size(label, size, max_width=available)
        self._canvas.text_at(label, x=indent, font_size=label_size)
        value_size = self._canvas.fit_font_size(value, size, max_width=self._width // 4)
        self._canvas.text_right(value, font_size=value_size, pad=self._price_pad)
        self._canvas.y += self._small_pitch

    def _summary(self) -> None:
        """Draw subtotal, tax, total, tender, and change."""
        self._amount("SUBTOTAL", f"{self._data.subtotal:.2f}", indent=self._summary_indent)
        self._amount("TAX", f"{self._data.vat:.2f}", indent=self._summary_indent)
        self._amount("**** TOTAL", f"{self._data.total:.2f}", indent=self._margin, strong=True)
        self._amount(
            "Check/Member Prntd",
            f"{self._checkout.check_member_printed:.2f}",
            indent=self._summary_indent,
        )
        self._amount("CHANGE", f"{self._checkout.change:.2f}", indent=self._summary_indent)
        self._canvas.y += round(self._width * 0.045)

    def _closeout(self) -> None:
        """Draw the per-class tax breakdown, unit count, and register stamp."""
        for line in self._checkout.tax_lines:
            label = f"{line.code} {line.rate * 100:.2f}% TAX"
            self._amount(label, f"{line.amount:.2f}", indent=self._margin)
        self._amount("TOTAL TAX", f"{self._data.vat:.2f}", indent=self._margin)
        self._amount(
            "TOTAL NUMBER OF ITEMS SOLD =",
            str(self._checkout.item_count),
            indent=self._margin,
        )
        self._left(
            f"{self._data.date} {self._data.time} {self._data.branch} "
            f"{self._checkout.terminal} {self._checkout.transaction} "
            f"{self._checkout.operator_id}"
        )
        self._left(f"OP#: {self._checkout.operator_id} Name: {self._checkout.operator}")

    def _left(self, text: str, *, size: int | None = None) -> None:
        """Draw one left-aligned line at the body size."""
        font_size = size or self._type_size
        font_size = self._canvas.fit_font_size(
            text, font_size, max_width=self._width - 2 * self._margin
        )
        self._canvas.text_at(text, x=self._margin, font_size=font_size)
        self._canvas.y += self._small_pitch

    def _footer(self) -> None:
        """Draw the closing thanks, tracked slogan, and warehouse stamp."""
        self._canvas.y += round(self._width * 0.020)
        thank_you = _tracked_mask(
            "Thank You!", self._canvas.font_path, self._type_size, round(self._width * 0.014)
        )
        self._canvas.center_mask(thank_you)
        self._canvas.y += thank_you.height + round(self._width * 0.010)
        come_again = _tracked_mask(
            "Please Come Again",
            self._canvas.font_path,
            self._type_size,
            round(self._width * 0.022),
        )
        self._canvas.center_mask(come_again)
        self._canvas.y += come_again.height + round(self._width * 0.018)
        self._center(
            f"Whse:{self._data.branch} Trm:{self._checkout.terminal} "
            f"Trn:{self._checkout.transaction} OP:{self._checkout.operator_id}",
            size=round(self._type_size * 0.94),
        )
