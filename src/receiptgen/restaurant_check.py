"""Render a paid table-service check with blue handwritten closeout marks."""

from __future__ import annotations

import random
from importlib.resources import files
from typing import Literal

from PIL import Image, ImageChops, ImageDraw, ImageFont

from .canvas import Canvas
from .layout import Layout
from .models import ReceiptData

Language = Literal["english", "hebrew"]
INK = 38
PEN = (44, 61, 111)

_TRANSLATIONS = {
    "hebrew": {
        "specials": "שאלו את המלצר על הספיישלים של היום",
        "order": "הזמנה: שולחן",
        "dine_in": "לסעודה במקום",
        "transaction": "עסקה",
        "subtotal": "סכום ביניים",
        "tax": "מס",
        "total": "סה״כ",
        "authorization": "אישור עסקת אשראי",
        "tip": "טיפ",
        "server": "מלצר:",
    },
    "english": {
        "specials": "Ask your server about today's specials",
        "order": "ORDER: Table",
        "dine_in": "Dine In",
        "transaction": "Transaction",
        "subtotal": "Subtotal",
        "tax": "Tax",
        "total": "Total",
        "authorization": "CREDIT CARD AUTH",
        "tip": "Tip",
        "server": "Server:",
    },
}

_DIGITS: dict[str, tuple[tuple[float, float], ...]] = {
    "0": (
        (0.50, 0.02),
        (0.78, 0.12),
        (0.88, 0.42),
        (0.81, 0.76),
        (0.58, 0.98),
        (0.31, 0.88),
        (0.12, 0.58),
        (0.18, 0.25),
        (0.50, 0.02),
    ),
    "1": ((0.18, 0.22), (0.47, 0.02), (0.51, 0.90), (0.27, 0.98), (0.72, 0.95)),
    "2": (
        (0.11, 0.20),
        (0.32, 0.03),
        (0.68, 0.05),
        (0.88, 0.25),
        (0.76, 0.43),
        (0.18, 0.85),
        (0.10, 0.97),
        (0.88, 0.93),
    ),
    "3": (
        (0.14, 0.10),
        (0.56, 0.03),
        (0.82, 0.18),
        (0.74, 0.39),
        (0.43, 0.47),
        (0.74, 0.53),
        (0.87, 0.72),
        (0.72, 0.91),
        (0.36, 0.99),
        (0.10, 0.87),
    ),
    "4": ((0.68, 0.99), (0.67, 0.02), (0.12, 0.63), (0.90, 0.60)),
    "5": (
        (0.82, 0.04),
        (0.20, 0.06),
        (0.17, 0.43),
        (0.53, 0.39),
        (0.79, 0.53),
        (0.84, 0.73),
        (0.65, 0.91),
        (0.31, 0.98),
        (0.08, 0.86),
    ),
    "6": (
        (0.76, 0.05),
        (0.46, 0.03),
        (0.20, 0.28),
        (0.11, 0.65),
        (0.25, 0.92),
        (0.61, 0.98),
        (0.83, 0.76),
        (0.76, 0.55),
        (0.48, 0.47),
        (0.17, 0.61),
    ),
    "7": ((0.08, 0.06), (0.89, 0.04), (0.55, 0.48), (0.26, 0.98)),
    "8": (
        (0.48, 0.49),
        (0.20, 0.35),
        (0.19, 0.13),
        (0.45, 0.02),
        (0.75, 0.14),
        (0.74, 0.32),
        (0.48, 0.49),
        (0.78, 0.64),
        (0.77, 0.85),
        (0.50, 0.98),
        (0.22, 0.85),
        (0.21, 0.66),
        (0.48, 0.49),
    ),
    "9": (
        (0.76, 0.48),
        (0.48, 0.53),
        (0.20, 0.39),
        (0.19, 0.17),
        (0.44, 0.02),
        (0.73, 0.13),
        (0.83, 0.43),
        (0.73, 0.78),
        (0.48, 0.98),
    ),
}


def _font(path: str, size: int, weight: int) -> ImageFont.FreeTypeFont:
    """Load Assistant at the requested variable-font weight."""
    font = ImageFont.truetype(path, size=max(1, size))
    try:
        axes = font.get_variation_axes()
    except OSError:
        return font
    if axes:
        values = [int(axis["default"]) for axis in axes]
        weight_axis = next(
            (index for index, axis in enumerate(axes) if "weight" in str(axis["name"]).lower()),
            0,
        )
        axis = axes[weight_axis]
        values[weight_axis] = max(int(axis["minimum"]), min(weight, int(axis["maximum"])))
        font.set_variation_by_axes(values)
    return font


def _smooth_stroke(
    draw: ImageDraw.ImageDraw,
    points: list[tuple[float, float]],
    *,
    width: int,
) -> None:
    """Draw a gently smoothed Catmull-Rom stroke with rounded ends."""
    if len(points) < 2:
        return
    extended = [points[0], *points, points[-1]]
    output: list[tuple[int, int]] = []
    for index in range(1, len(extended) - 2):
        p0, p1, p2, p3 = extended[index - 1 : index + 3]
        for step in range(8):
            t = step / 8
            t2, t3 = t * t, t * t * t
            x = 0.5 * (
                2 * p1[0]
                + (-p0[0] + p2[0]) * t
                + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3
            )
            y = 0.5 * (
                2 * p1[1]
                + (-p0[1] + p2[1]) * t
                + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3
            )
            output.append((round(x), round(y)))
    output.append((round(points[-1][0]), round(points[-1][1])))
    draw.line(output, fill=255, width=width, joint="curve")
    radius = max(1, width // 2)
    for x, y in (output[0], output[-1]):
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=255)


class RestaurantCheckRenderer:
    """Typeset a paid restaurant check in English or Hebrew."""

    def __init__(
        self,
        data: ReceiptData,
        layout: Layout,
        canvas: Canvas,
        language: Language,
    ) -> None:
        """Store the transaction and derive all geometry from the paper width."""
        paid_data = getattr(data, "paid_restaurant", None)
        if paid_data is None:
            raise ValueError("a paid restaurant check needs paid_restaurant data")
        if language not in _TRANSLATIONS:
            raise ValueError("language must be 'english' or 'hebrew'")
        self._data = data
        self._paid = paid_data
        self._layout = layout
        self._canvas = canvas
        self._width = layout.width
        self._scale = self._width / 660
        self._margin = max(4, round(self._width * 0.065))
        self._language = language
        self._direction = "rtl" if language == "hebrew" else "ltr"
        self._copy = _TRANSLATIONS[language]
        self._font_path = str(canvas.font_path)
        self._draw = ImageDraw.Draw(canvas.image)
        self._rules = ImageDraw.Draw(canvas.image)
        self._pen = Image.new("L", canvas.image.size, 0)
        self._pen_draw = ImageDraw.Draw(self._pen)
        self._pen_positions: list[tuple[str, int, int, int]] = []

    def render(self) -> Image.Image:
        """Render the flat paper and overlay the seed-stable blue pen marks."""
        self._canvas.y = 0
        self._header()
        self._transaction()
        self._items()
        self._summary()
        self._authorization()
        self._handwritten_closeout()
        self._signature()
        self._finish()
        return self._canvas.image

    def _measure(
        self, text: str, size: int, weight: int, direction: str
    ) -> tuple[int, int, int, int]:
        font = _font(self._font_path, size, weight)
        box = self._draw.textbbox((0, 0), text, font=font, direction=direction)
        return box

    def _text(
        self,
        text: str,
        *,
        y: int,
        size_ratio: float,
        weight: int = 400,
        align: Literal["left", "center", "right"] = "center",
        direction: str | None = None,
        max_width: int | None = None,
        x_position: int | None = None,
        right_edge: int | None = None,
        fill: int = INK,
    ) -> int:
        """Draw a fitted text line and return its scaled ink width."""
        text_direction = direction or self._direction
        size = max(7, round(self._width * size_ratio))
        width_limit = max_width or self._width - 2 * self._margin
        while size > 7:
            box = self._measure(text, size, weight, text_direction)
            if box[2] - box[0] <= width_limit:
                break
            size -= 1
        font = _font(self._font_path, size, weight)
        box = self._draw.textbbox((0, 0), text, font=font, direction=text_direction)
        ink_width = max(1, box[2] - box[0])
        if align == "center":
            x = (self._width - ink_width) // 2
        elif align == "right":
            x = (self._width - self._margin if right_edge is None else right_edge) - ink_width
        else:
            x = self._margin if x_position is None else x_position
        self._canvas._ensure_height(y + max(size * 2, 30))
        self._draw = ImageDraw.Draw(self._canvas.image)
        self._draw.text(
            (x - box[0], y - box[1]),
            text,
            fill=fill,
            font=font,
            direction=text_direction,
            language="he" if self._language == "hebrew" else "en",
        )
        return ink_width

    def _centered(
        self,
        text: str,
        y: int,
        size: float,
        *,
        weight: int = 400,
        direction: str | None = None,
    ) -> None:
        self._text(
            text,
            y=y,
            size_ratio=size,
            weight=weight,
            align="center",
            direction=direction,
        )

    def _header(self) -> None:
        """Print the original mark and centered business details."""
        width = round(self._width * 0.127)
        height = round(width * 324 / 336)
        asset = files("receiptgen").joinpath("resources/logos/cinder-fig.png")
        with asset.open("rb") as stream:
            mark = Image.open(stream).convert("RGBA")
        mark = mark.resize((width, height), Image.Resampling.LANCZOS)
        dark_shape = Image.eval(mark.convert("L"), lambda pixel: 255 if pixel < 128 else 0)
        mask = ImageChops.multiply(mark.getchannel("A"), dark_shape)
        self._canvas.y = round(self._width * 0.026)
        self._canvas._ensure_height(self._canvas.y + height + 2)
        x = (self._width - width) // 2
        self._canvas.image.paste(INK, (x, self._canvas.y), mask)
        self._canvas.y += height + round(self._width * 0.019)
        self._draw = ImageDraw.Draw(self._canvas.image)

        store = self._data.store.upper()
        self._centered(
            store,
            self._canvas.y,
            30 / 660,
            weight=700,
            direction=self._content_direction(store),
        )
        self._canvas.y += round(self._width * 0.061)
        for line in (*self._data.address.splitlines(), self._data.phone):
            self._centered(
                line,
                self._canvas.y,
                21 / 660,
                direction=self._content_direction(line),
            )
            self._canvas.y += round(self._width * 0.038)
        self._centered(self._copy["specials"], self._canvas.y, 17 / 660)
        self._canvas.y += round(self._width * 0.057)

    def _content_direction(self, text: str) -> str:
        """Keep Latin-only address details left-to-right on the Hebrew layout."""
        has_hebrew = any("\u0590" <= character <= "\u05ff" for character in text)
        return "rtl" if has_hebrew else "ltr"

    def _transaction(self) -> None:
        """Print the dine-in/table heading and transaction identifiers."""
        table_line = f"{self._copy['order']} {self._paid.table}"
        self._centered(table_line, self._canvas.y, 28 / 660, weight=700)
        self._canvas.y += round(self._width * 0.055)
        self._centered(self._copy["dine_in"], self._canvas.y, 25 / 660, weight=700)
        self._canvas.y += round(self._width * 0.061)
        date_line = self._format_timestamp(self._data.date, self._data.time)
        self._centered(date_line, self._canvas.y, 20 / 660, direction="ltr")
        self._canvas.y += round(self._width * 0.043)
        self._centered(
            f"{self._copy['transaction']} {self._data.receipt_id}",
            self._canvas.y,
            20 / 660,
        )
        self._canvas.y += round(self._width * 0.078)

    @staticmethod
    def _format_timestamp(date: str, time: str | None) -> str:
        """Use a stable compact English timestamp when the date is US numeric."""
        try:
            month, day, year = date.replace("-", "/").split("/")
            month_number = int(month)
            day_number = int(day)
            year_number = int(year)
            if year_number < 100:
                year_number += 2000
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
            date_text = f"{day_number:02d}-{months[month_number - 1]}-{year_number}"
        except (ValueError, IndexError):
            date_text = date
        if not time:
            return date_text
        try:
            raw = time.upper().replace(" ", "")
            suffix = "P" if raw.endswith("PM") else "A" if raw.endswith("AM") else ""
            clock = raw.removesuffix("AM").removesuffix("PM")
            if suffix:
                hour, minute = clock.split(":", maxsplit=1)
                date_time = f"{date_text} {int(hour)}:{minute[:2]}:00{suffix}"
            else:
                date_time = f"{date_text} {time}"
        except (ValueError, IndexError):
            date_time = f"{date_text} {time}"
        return date_time

    def _draw_column(self, text: str, *, y: int, size: float, edge: int, direction: str) -> int:
        ratio = self._scale
        font_size = max(7, round(size * ratio))
        maximum = max(7, round(edge - 2 * self._margin))
        while font_size > 7:
            box = self._measure(text, font_size, 400, direction)
            if box[2] - box[0] <= maximum:
                break
            font_size -= 1
        font = _font(self._font_path, font_size, 400)
        box = self._draw.textbbox((0, 0), text, font=font, direction=direction)
        width = box[2] - box[0]
        x = edge - width
        self._canvas._ensure_height(y + font_size * 2)
        self._draw = ImageDraw.Draw(self._canvas.image)
        self._draw.text(
            (x - box[0], y - box[1]),
            text,
            font=font,
            fill=INK,
            direction=direction,
            language="he" if direction == "rtl" else "en",
        )
        return width

    def _items(self) -> None:
        """Render quantity, description, and price columns with language mirroring."""
        rtl = self._language == "hebrew"
        row_pitch = round(self._width * 0.073)
        base_y = self._canvas.y
        quantity = self._data.items
        for item in quantity:
            y = self._canvas.y
            if not rtl:
                self._text(
                    f"{item.quantity:g}",
                    y=y,
                    size_ratio=22 / 660,
                    align="left",
                    direction="ltr",
                    max_width=round(self._width * 0.08),
                )
                self._text(
                    item.name,
                    y=y,
                    size_ratio=22 / 660,
                    align="left",
                    direction="ltr",
                    max_width=round(self._width * 0.66),
                    x_position=self._margin + round(self._width * 0.058),
                )
                self._text(
                    f"${item.total:.2f}",
                    y=y,
                    size_ratio=22 / 660,
                    align="right",
                    direction="ltr",
                    max_width=round(self._width * 0.22),
                )
            else:
                self._text(
                    f"{item.quantity:g}",
                    y=y,
                    size_ratio=22 / 660,
                    align="right",
                    direction="ltr",
                    max_width=round(self._width * 0.08),
                )
                self._text(
                    item.name,
                    y=y,
                    size_ratio=22 / 660,
                    align="right",
                    direction="rtl",
                    max_width=round(self._width * 0.66),
                    right_edge=self._width - self._margin - round(self._width * 0.085),
                )
                self._text(
                    f"${item.total:.2f}",
                    y=y,
                    size_ratio=22 / 660,
                    align="left",
                    direction="ltr",
                    max_width=round(self._width * 0.22),
                )
            self._canvas.y += row_pitch
            for modifier in item.modifiers:
                self._text(
                    modifier.name,
                    y=self._canvas.y,
                    size_ratio=19 / 660,
                    align="right",
                    direction="rtl" if rtl else "ltr",
                    max_width=round(self._width * 0.80),
                )
                self._canvas.y += round(self._width * 0.041)
        self._canvas.y = max(self._canvas.y, base_y + round(self._width * 0.073) * len(quantity))
        self._canvas.y += round(self._width * 0.026)

    def _money_row(self, label: str, amount: float, *, size: float, bold: bool = False) -> None:
        amount_text = f"${amount:.2f}"
        self._draw_labeled_amount(label, amount_text, y=self._canvas.y, size=size, bold=bold)
        self._canvas.y += round(self._width * (0.059 if size >= 26 / 660 else 0.050))

    def _draw_labeled_amount(
        self, label: str, amount: str, *, y: int, size: float, bold: bool
    ) -> None:
        rtl = self._language == "hebrew"
        label_direction = "rtl" if rtl else "ltr"
        label_align = "right" if rtl else "left"
        label_edge = self._width - self._margin if rtl else self._margin
        label_size = max(7, round(self._width * size))
        amount_size = label_size
        label_font = _font(self._font_path, label_size, 700 if bold else 400)
        amount_font = _font(self._font_path, amount_size, 700 if bold else 400)
        label_box = self._draw.textbbox((0, 0), label, font=label_font, direction=label_direction)
        amount_box = self._draw.textbbox((0, 0), amount, font=amount_font, direction="ltr")
        label_width = label_box[2] - label_box[0]
        amount_width = amount_box[2] - amount_box[0]
        label_x = label_edge - label_width if label_align == "right" else label_edge
        amount_x = self._margin if rtl else self._width - self._margin - amount_width
        self._canvas._ensure_height(y + label_size * 2)
        self._draw = ImageDraw.Draw(self._canvas.image)
        self._draw.text(
            (label_x - label_box[0], y - label_box[1]),
            label,
            fill=INK,
            font=label_font,
            direction=label_direction,
            language="he" if rtl else "en",
        )
        self._draw.text(
            (amount_x - amount_box[0], y - amount_box[1]),
            amount,
            fill=INK,
            font=amount_font,
            direction="ltr",
        )

    def _summary(self) -> None:
        """Print subtotal, tax, and emphasized pre-tip total."""
        self._rule()
        self._money_row(self._copy["subtotal"], self._data.subtotal, size=22 / 660, bold=True)
        self._money_row(self._copy["tax"], self._data.vat, size=21 / 660)
        self._canvas.y += round(self._width * 0.015)
        self._money_row(self._copy["total"], self._data.total, size=27 / 660, bold=True)

    def _rule(self) -> None:
        """Draw the light section rule used to separate totals and closeout."""
        self._canvas._ensure_height(self._canvas.y + max(2, round(self._width * 0.004)))
        self._draw = ImageDraw.Draw(self._canvas.image)
        y = self._canvas.y
        self._draw.line(
            (self._margin, y, self._width - self._margin, y),
            fill=110,
            width=max(1, round(self._width * 0.0025)),
        )
        self._canvas.y += round(self._width * 0.047)

    def _authorization(self) -> None:
        """Print card authorization, brand digits, and the pre-tip amount."""
        self._canvas.y += round(self._width * 0.013)
        self._text(
            self._copy["authorization"],
            y=self._canvas.y,
            size_ratio=20 / 660,
            align="left" if self._language == "english" else "right",
            max_width=round(self._width * 0.70),
        )
        self._canvas.y += round(self._width * 0.051)
        if self._language == "english":
            self._text(
                f"{self._paid.card_brand.upper()} {self._paid.card_last_four}",
                y=self._canvas.y,
                size_ratio=20 / 660,
                align="left",
                direction="ltr",
            )
            self._text(
                f"${self._data.total:.2f}",
                y=self._canvas.y,
                size_ratio=20 / 660,
                align="right",
                direction="ltr",
            )
        else:
            self._text(
                f"${self._data.total:.2f}",
                y=self._canvas.y,
                size_ratio=20 / 660,
                align="left",
                direction="ltr",
            )
            self._text(
                f"{self._paid.card_brand.upper()} {self._paid.card_last_four}",
                y=self._canvas.y,
                size_ratio=20 / 660,
                align="right",
                direction="ltr",
            )
        self._canvas.y += round(self._width * 0.077)

    def _handwritten_closeout(self) -> None:
        """Leave room for blue pen entries after each printed label."""
        rtl = self._language == "hebrew"
        self._text(
            self._copy["tip"],
            y=self._canvas.y,
            size_ratio=23 / 660,
            align="right" if rtl else "left",
        )
        tip_y = self._canvas.y - round(self._width * 0.020)
        tip_text = f"{self._paid.tip:.2f}"
        if rtl:
            tip_x = self._margin + round(self._width * 0.20)
        else:
            tip_x = self._width - self._margin - round(self._width * 0.20)
        self._pen_positions.append((tip_text, tip_x, tip_y, round(self._width * 0.052)))
        self._canvas.y += round(self._width * 0.105)

        self._text(
            self._copy["total"],
            y=self._canvas.y,
            size_ratio=23 / 660,
            align="right" if rtl else "left",
        )
        total_y = self._canvas.y - round(self._width * 0.024)
        total_text = f"{self._paid.final_total:.2f}"
        if rtl:
            total_x = self._margin + round(self._width * 0.16)
        else:
            total_x = self._width - self._margin - round(self._width * 0.25)
        self._pen_positions.append((total_text, total_x, total_y, round(self._width * 0.052)))
        self._canvas.y += round(self._width * 0.086)
        self._canvas._ensure_height(self._canvas.y + 4)

    def _hand_amount(self, value: str, x: int, y: int, height: int) -> None:
        """Draw a blue, slightly irregular handwritten amount into its mask."""
        cursor = x
        width = max(7, round(height * 0.53))
        for index, character in enumerate(value):
            if character == ".":
                dot_y = y + round(height * 0.80)
                self._pen_draw.ellipse(
                    (cursor + 2, dot_y, cursor + 4, dot_y + 2),
                    fill=255,
                )
                cursor += max(5, round(height * 0.28))
                continue
            glyph_width = max(7, round(width * 0.72)) if character == "1" else width
            variation = (index % 3 - 1) * max(1, height // 24)
            points = [
                (
                    cursor + px * glyph_width + (1 - py) * height * 0.08,
                    y + variation + py * height,
                )
                for px, py in _DIGITS[character]
            ]
            _smooth_stroke(self._pen_draw, points, width=max(2, round(height * 0.085)))
            cursor += glyph_width + max(2, round(height * 0.12))

    def _signature(self) -> None:
        """Add a fictional seed-derived scribble and printed server attribution."""
        self._canvas.y += round(self._width * 0.047)
        signature_height = max(15, round(self._width * 0.075))
        self._canvas._ensure_height(self._canvas.y + signature_height + round(self._width * 0.08))
        self._pen = Image.new("L", self._canvas.image.size, 0)
        self._pen_draw = ImageDraw.Draw(self._pen)
        rng = random.Random(f"restaurant-check-signature:{self._data.receipt_id}")
        center_x = self._width // 2
        baseline = self._canvas.y + signature_height // 2
        raw = [
            (-104, 3),
            (-94, -10),
            (-79, -16),
            (-70, -9),
            (-77, -1),
            (-88, 6),
            (-78, 11),
            (-62, 8),
            (-52, -24),
            (-42, -31),
            (-33, -22),
            (-43, -9),
            (-50, -4),
            (-47, 8),
            (-34, 3),
            (-25, -8),
            (-16, -5),
            (-11, 7),
            (-2, 6),
            (6, -5),
            (17, -8),
            (22, -1),
            (14, 7),
            (8, 9),
            (21, 11),
            (32, 6),
            (41, -6),
            (45, -11),
            (51, 5),
            (62, 7),
            (71, 1),
            (77, -24),
            (85, -32),
            (93, -18),
            (85, -5),
            (78, 2),
            (73, 8),
            (86, 4),
            (100, -8),
            (111, -11),
            (101, 1),
            (110, 8),
            (123, 6),
            (136, -1),
            (146, -4),
            (158, 3),
        ]
        amplitude = signature_height / 88
        points = [
            (
                center_x + round(x * self._scale * 0.60) + rng.randint(-1, 1),
                baseline + round(y * amplitude) + rng.randint(-1, 1),
            )
            for x, y in raw
        ]
        _smooth_stroke(self._pen_draw, points, width=max(2, round(self._width * 0.0045)))
        underline = [
            (center_x - round(self._width * 0.17), baseline + round(self._width * 0.012)),
            (center_x, baseline + round(self._width * 0.014)),
            (center_x + round(self._width * 0.16), baseline + round(self._width * 0.011)),
        ]
        _smooth_stroke(self._pen_draw, underline, width=max(1, round(self._width * 0.0028)))

        self._canvas.y += signature_height + round(self._width * 0.022)
        self._draw = ImageDraw.Draw(self._canvas.image)
        self._draw.line(
            (self._margin, self._canvas.y, self._width - self._margin, self._canvas.y),
            fill=100,
            width=max(1, round(self._width * 0.0025)),
        )
        self._canvas.y += round(self._width * 0.025)
        server = str(self._paid.server).upper()
        server_line = f"{self._copy['server']} {server}" if self._language == "hebrew" else server
        self._centered(server_line, self._canvas.y, 19 / 660, weight=700)
        self._canvas.y += round(self._width * 0.07)

    def _finish(self) -> None:
        """Crop to printed content, add paper margin, then tint pen strokes blue."""
        # Draw amount marks now that the final canvas height is known.
        previous_pen = self._pen
        self._pen = Image.new("L", self._canvas.image.size, 0)
        self._pen.paste(previous_pen, (0, 0))
        self._pen_draw = ImageDraw.Draw(self._pen)
        for index, (value, x, y, height) in enumerate(self._pen_positions):
            self._hand_amount(value, x, y, height)
            if index == 1:
                amount_width = round(height * (len(value.replace(".", "")) * 0.65 + 0.30))
                underline_y = y + height + max(2, round(height * 0.05))
                self._pen_draw.line(
                    (x - 3, underline_y, x + amount_width, underline_y),
                    fill=255,
                    width=max(1, round(height * 0.08)),
                )

        # Keep image and pen aligned while removing unused initial-canvas rows.
        pixels = self._canvas.image
        ink_bounds = ImageChops.difference(
            pixels.convert("L"), Image.new("L", pixels.size, 255)
        ).getbbox()
        pen_bounds = self._pen.getbbox()
        bounds = [box for box in (ink_bounds, pen_bounds) if box is not None]
        if bounds:
            top = min(box[1] for box in bounds)
            bottom = max(box[3] for box in bounds)
            white = max(0, round(self._width * 0.025))
            top = max(0, top - white)
            bottom = min(pixels.height, bottom + round(self._width * 0.045))
            pixels = pixels.crop((0, top, self._width, bottom))
            self._pen = self._pen.crop((0, top, self._width, bottom))
        rgb = pixels.convert("RGB")
        if self._pen.getbbox() is not None:
            rgb.paste(PEN, (0, 0, rgb.width, rgb.height), self._pen)
        self._canvas._image = rgb
