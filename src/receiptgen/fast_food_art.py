"""Original graphics for the fast-food paper and its adhesive labels."""

from __future__ import annotations

import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from .config import FastFoodVariation
from .resources import language_dir

_RED = (184, 31, 39)
_GOLD = (236, 176, 35)
FOLD_HEIGHT = 0.433
_DIGIT_STROKES = (
    (((3, 1), (7, 1), (9, 4), (9, 23), (7, 26), (3, 26), (1, 23), (1, 4), (3, 1)),),
    (((2, 4), (4, 4), (6, 1), (6, 26)),),
    (((1, 7), (1, 4), (3, 1), (7, 1), (9, 4), (9, 9), (8, 12), (1, 23), (1, 26), (9, 26)),),
    (
        (
            (1, 3),
            (3, 1),
            (7, 1),
            (9, 4),
            (9, 10),
            (6, 13),
            (9, 16),
            (9, 23),
            (7, 26),
            (3, 26),
            (1, 24),
        ),
        ((4, 13), (6, 13)),
    ),
    (((7, 1), (1, 17), (10, 17)), ((7, 1), (7, 26))),
    (((9, 1), (2, 1), (1, 12), (6, 12), (9, 15), (9, 23), (7, 26), (3, 26), (1, 24)),),
    (
        (
            (8, 1),
            (5, 1),
            (2, 5),
            (1, 10),
            (1, 23),
            (3, 26),
            (7, 26),
            (9, 23),
            (9, 16),
            (7, 13),
            (3, 13),
            (1, 16),
        ),
    ),
    (((1, 1), (9, 1), (9, 4), (5, 14), (4, 19), (4, 26)),),
    (
        (
            (5, 13),
            (2, 12),
            (1, 9),
            (1, 4),
            (3, 1),
            (7, 1),
            (9, 4),
            (9, 9),
            (8, 12),
            (5, 13),
            (2, 15),
            (1, 18),
            (1, 23),
            (3, 26),
            (7, 26),
            (9, 23),
            (9, 18),
            (8, 15),
            (5, 13),
        ),
    ),
    (
        (
            (9, 11),
            (7, 14),
            (3, 14),
            (1, 11),
            (1, 4),
            (3, 1),
            (7, 1),
            (9, 4),
            (9, 20),
            (8, 24),
            (6, 26),
            (3, 26),
            (1, 24),
            (1, 22),
        ),
    ),
)


def pickup_number_mask(number: str, height: int) -> Image.Image:
    """Build a tall, condensed pickup number from a thermal printer dot grid."""
    grid = Image.new("L", (12 * len(number) - 1, 28))
    draw = ImageDraw.Draw(grid)
    for index, digit in enumerate(number):
        for stroke in _DIGIT_STROKES[int(digit)]:
            draw.line([(12 * index + x, y) for x, y in stroke], fill=255, width=2)
    width = round(height * grid.width / grid.height * 0.88)
    return grid.resize((width, height), Image.Resampling.BILINEAR)


def _reverse_print(
    paper: Image.Image,
    font_path: Path,
    rng: random.Random,
    *,
    variation_rng: random.Random | None = None,
    language: str = "english",
) -> None:
    """Let soft, laterally reversed back printing show through the paper."""
    width, height = paper.size
    mask = Image.new("L", paper.size)
    draw = ImageDraw.Draw(mask)
    title = ImageFont.truetype(str(font_path), max(7, round(width * 0.061)))
    body = ImageFont.truetype(str(font_path), max(6, round(width * 0.028)))
    hebrew = language == "hebrew"
    direction = "rtl" if hebrew else "ltr"
    text_kwargs = {"direction": direction} if hebrew else {}
    if hebrew:
        blocks = (
            (0.07, "הזמינו מראש"),
            (0.21, "טרי מהגריל"),
            (0.30, "מוכן לפי הזמנה"),
            (0.42, "איסוף מהיר"),
            (0.54, "עיינו בתפריט"),
            (0.67, "מוכן לפי הזמנה"),
            (0.79, "טרי מהגריל"),
            (0.89, "הזמינו מראש"),
        )
        lines = ("הזמינו מראש לאיסוף", "עיינו בתפריט בחנות")
        line_choices = (
            ("הזמינו מראש לאיסוף", "עיינו בתפריט בחנות"),
            ("תודה שעצרתם", "נתראה בפעם הבאה"),
            ("ההזמנה הבאה שלכם מחכה", "סרקו לעיון בתפריט"),
        )
    else:
        blocks = (
            (0.07, "ORDER AHEAD"),
            (0.21, "FRESH OFF THE GRILL"),
            (0.30, "MADE TO ORDER"),
            (0.42, "QUICK PICKUP"),
            (0.54, "CHECK THE MENU"),
            (0.67, "MADE TO ORDER"),
            (0.79, "FRESH OFF THE GRILL"),
            (0.89, "ORDER AHEAD"),
        )
        lines = ("ORDER AHEAD FOR PICKUP", "CHECK THE MENU IN STORE")
        line_choices = (
            ("ORDER AHEAD FOR PICKUP", "CHECK THE MENU IN STORE"),
            ("THANKS FOR STOPPING BY", "SEE YOU NEXT TIME"),
            ("YOUR NEXT ORDER AWAITS", "SCAN TO EXPLORE THE MENU"),
        )
    qr_top = 0.29
    if variation_rng is not None:
        headlines = [headline for _, headline in blocks]
        variation_rng.shuffle(headlines)
        lines = variation_rng.choice(line_choices)
        qr_top = variation_rng.uniform(0.28, 0.64) if variation_rng.random() < 0.8 else None

    for index, (top, headline) in enumerate(blocks):
        x_range = (0.31, 0.34) if top == 0.30 else (0.09, 0.23)
        x = round(width * rng.uniform(*x_range))
        y = round(height * top + width * rng.uniform(-0.04, 0.04))
        density = rng.randint(24, 36) + (17 if top in (0.30, 0.42) else 0)
        line_density = (rng.randint(15, 25), rng.randint(10, 20))
        if variation_rng is not None:
            headline = headlines[index]
            x = round(width * variation_rng.uniform(0.07, 0.25))
            y += round(height * variation_rng.uniform(-0.03, 0.03))
        draw.text(
            (x, y),
            headline,
            font=title,
            fill=density,
            stroke_width=1,
            stroke_fill=density,
            **text_kwargs,
        )
        draw.text(
            (x, y + round(width * 0.083)),
            lines[0],
            font=body,
            fill=line_density[0],
            **text_kwargs,
        )
        draw.text(
            (x, y + round(width * 0.13)),
            lines[1],
            font=body,
            fill=line_density[1],
            **text_kwargs,
        )
    if qr_top is not None:
        qr_path = language_dir("english") / "fast_food" / "art" / "back-print-qr.png"
        with Image.open(qr_path) as qr:
            side = round(width * 0.24)
            ink = ImageOps.invert(qr.convert("L")).resize((side, side), Image.Resampling.NEAREST)
            mask.paste(33, (round(width * 0.055), round(height * qr_top)), ink)
    if variation_rng is not None:
        opacity = variation_rng.uniform(0.88, 1.0)
        mask = mask.point(lambda value: round(value * opacity))
    mask = ImageOps.mirror(mask).filter(ImageFilter.GaussianBlur(max(0.6, width / 220)))
    paper.paste((47, 55, 59), (0, 0, width, height), mask)


def _folded_corner(paper: Image.Image, rng: random.Random) -> Image.Image:
    """Shade the lower-right folded corner."""
    width, height = paper.size
    x = np.linspace(0, 1, width, dtype=np.float32)
    thickness = max(1.1, width * 0.0038)
    pixels = np.asarray(paper, dtype=np.float32)
    corner = np.arange(height - 1, -1, -1, dtype=np.float32)[:, None] + (1 - x) * width
    diagonal = corner - width * rng.uniform(0.15, 0.22)
    edge_shadow = np.exp(-((diagonal / (thickness * 1.8)) ** 2))
    flap = np.clip(-diagonal / (width * 0.18), 0, 1)
    pixels *= 1 - (0.074 * edge_shadow + 0.045 * flap)[..., None]
    return Image.fromarray(np.clip(pixels, 0, 255).astype(np.uint8), "RGB")


_PALETTES: dict[str, tuple[tuple[int, int, int], tuple[int, int, int]]] = {
    "red-gold": (_RED, _GOLD),
    "brick-navy": ((150, 45, 40), (36, 60, 96)),
    "green-gold": ((36, 104, 70), _GOLD),
}

_STOCK_COLORS: dict[str, tuple[int, int, int]] = {
    "cream": (248, 247, 237),
    "warm-white": (252, 250, 242),
    "kraft": (226, 212, 186),
}

STAMP_KINDS = ("burger", "chicken", "fries", "drink")
STAMP_PALETTES = tuple(_PALETTES)
STAMP_STOCKS = tuple(_STOCK_COLORS)

# Prototype hook for the comparison-sheet script. It forces one stamp option
# so a single choice can be reviewed in isolation. Not part of the public API.
STAMP_OVERRIDES: dict[str, object] | None = None

_STAMP_ANCHORS = (
    (0.40, 0.02),
    (0.46, -0.12),
    (0.52, 0.05),
    (0.58, -0.04),
    (0.63, 0.10),
    (0.66, -0.02),
)
_FULLY_VISIBLE_ANCHORS = (0, 2, 4)


def _emblem_mark(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    size: int,
    *,
    kind: str,
    primary: tuple[int, int, int],
    secondary: tuple[int, int, int],
) -> None:
    """Draw one fictional food emblem inside a circular mark."""

    def point(dx: float, dy: float) -> tuple[int, int]:
        return x + round(dx * size), y + round(dy * size)

    draw.ellipse((point(0, 0), point(1, 1)), fill=primary)
    if kind == "burger":
        draw.pieslice((point(0.24, 0.23), point(0.76, 0.69)), 180, 360, fill=secondary)
        draw.rounded_rectangle(
            (point(0.24, 0.49), point(0.76, 0.55)), radius=max(1, size // 36), fill=secondary
        )
        draw.rounded_rectangle(
            (point(0.28, 0.59), point(0.72, 0.69)), radius=max(1, size // 25), fill=secondary
        )
        for dx, dy in ((0.40, 0.38), (0.5, 0.32), (0.60, 0.38)):
            draw.ellipse(
                (point(dx - 0.018, dy - 0.018), point(dx + 0.018, dy + 0.018)), fill=primary
            )
    elif kind == "chicken":
        draw.ellipse((point(0.22, 0.30), point(0.70, 0.76)), fill=secondary)
        draw.ellipse((point(0.58, 0.24), point(0.76, 0.42)), fill=secondary)
        draw.line((point(0.68, 0.32), point(0.82, 0.20)), fill=secondary, width=max(2, size // 18))
        draw.ellipse((point(0.78, 0.12), point(0.88, 0.22)), fill=_STOCK_COLORS["cream"])
        draw.ellipse((point(0.84, 0.18), point(0.94, 0.28)), fill=_STOCK_COLORS["cream"])
    elif kind == "fries":
        for dx in (0.32, 0.41, 0.50, 0.59, 0.68):
            draw.rounded_rectangle(
                (point(dx - 0.030, 0.20), point(dx + 0.030, 0.52)),
                radius=max(1, size // 40),
                fill=secondary,
            )
        draw.polygon(
            (point(0.26, 0.42), point(0.74, 0.42), point(0.66, 0.80), point(0.34, 0.80)),
            fill=secondary,
        )
        draw.line((point(0.40, 0.52), point(0.60, 0.52)), fill=primary, width=max(1, size // 30))
    elif kind == "drink":
        draw.polygon(
            (point(0.32, 0.30), point(0.68, 0.30), point(0.62, 0.80), point(0.38, 0.80)),
            fill=secondary,
        )
        draw.rectangle((point(0.27, 0.24), point(0.73, 0.32)), fill=secondary)
        draw.line((point(0.57, 0.24), point(0.66, 0.08)), fill=secondary, width=max(2, size // 16))
        draw.line((point(0.38, 0.40), point(0.62, 0.40)), fill=primary, width=max(1, size // 30))


def _stamp_options(rng: random.Random) -> dict[str, object]:
    """Sample one stamp's appearance, honoring prototype overrides."""

    def forced(name: str) -> object | None:
        return STAMP_OVERRIDES.get(name) if STAMP_OVERRIDES else None

    kind = forced("kind") or rng.choices(STAMP_KINDS, weights=(60, 15, 15, 10))[0]
    palette = forced("palette") or rng.choices(STAMP_PALETTES, weights=(70, 15, 15))[0]
    stock = forced("stock") or rng.choices(STAMP_STOCKS, weights=(75, 15, 10))[0]
    perforated = forced("perforated")
    if perforated is None:
        perforated = rng.random() < 0.20
    wear = forced("wear")
    if wear is None:
        wear = rng.uniform(0.0, 0.12)
    return {
        "kind": kind,
        "palette": palette,
        "stock": stock,
        "perforated": perforated,
        "wear": wear,
    }


def _sticker(
    paper: Image.Image,
    *,
    x: int,
    y: int,
    angle: float,
    size: int,
    noise: np.random.Generator,
    kind: str = "burger",
    palette: str = "red-gold",
    stock: str = "cream",
    perforated: bool = False,
    wear: float = 0.0,
) -> None:
    """Paste a slightly tilted die-cut paper label and its contact shadow."""
    primary, secondary = _PALETTES[palette]
    stock_color = _STOCK_COLORS[stock]
    tag = Image.new("RGBA", (size, round(size * 1.18)))
    draw = ImageDraw.Draw(tag)
    edge = tuple(max(0, channel - 18) for channel in stock_color)
    draw.rounded_rectangle(
        (0, 0, tag.width - 1, tag.height - 1),
        radius=max(2, size // 16),
        fill=stock_color,
        outline=edge,
    )
    if perforated:
        _perforated_edge(draw, tag.width, tag.height, size, edge)
    badge = round(size * 0.77)
    _emblem_mark(
        draw,
        (size - badge) // 2,
        (tag.height - badge) // 2,
        badge,
        kind=kind,
        primary=primary,
        secondary=secondary,
    )
    pixels = np.array(tag, dtype=np.float32)
    yy, xx = np.ogrid[0 : tag.height, 0:size]
    corner = np.exp(-(((xx / size - 0.91) / 0.22) ** 2 + ((yy / tag.height - 0.93) / 0.24) ** 2))
    glare = np.exp(-(((xx / size - 0.34) / 0.36) ** 2 + ((yy / tag.height - 0.35) / 0.22) ** 2))
    grain = noise.normal(0, 1.8, (tag.height, size))
    ink = pixels[..., 0] - pixels[..., 1] > 37
    pixels[..., :3] += (grain + 9 * glare - 13 * corner)[..., None]
    pixels[..., :3] += (ink * (8 * glare + noise.normal(0, 2.2, ink.shape)))[..., None]
    tag = Image.fromarray(np.clip(pixels, 0, 255).astype(np.uint8))
    if wear > 0:
        alpha = np.array(tag.getchannel("A"), dtype=np.float32)
        distance = np.sqrt((xx / size - 1.0) ** 2 + (yy / tag.height - 1.0) ** 2)
        alpha *= 1 - wear * np.clip((distance - 0.55) / 0.75, 0, 1)
        tag.putalpha(Image.fromarray(alpha.astype(np.uint8)))
    tag = tag.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    shadow = Image.new("L", paper.size)
    alpha = tag.getchannel("A")
    shadow.paste(alpha, (x + max(1, size // 25), y + max(1, size // 19)))
    shadow = shadow.filter(ImageFilter.GaussianBlur(max(1, size / 24)))
    paper.paste((76, 65, 57), (0, 0, *paper.size), shadow.point(lambda value: value * 0.19))
    contact = Image.new("L", paper.size)
    contact.paste(alpha, (x + 1, y + 1))
    contact = contact.filter(ImageFilter.GaussianBlur(0.8))
    paper.paste((76, 65, 57), (0, 0, *paper.size), contact.point(lambda value: value * 0.16))
    paper.paste(tag, (x, y), tag)


def _perforated_edge(
    draw: ImageDraw.ImageDraw,
    width: int,
    height: int,
    size: int,
    ink: tuple[int, int, int],
) -> None:
    """Draw a dashed die-cut line inside the label border."""
    inset = max(3, size // 20)
    dash = max(2, size // 26)
    step = dash * 2
    for start in range(inset, width - inset, step):
        end = min(start + dash, width - inset)
        draw.line((start, inset, end, inset), fill=ink)
        draw.line((start, height - inset, end, height - inset), fill=ink)
    for start in range(inset + step, height - inset, step):
        end = min(start + dash, height - inset)
        draw.line((inset, start, inset, end), fill=ink)
        draw.line((width - inset, start, width - inset, end), fill=ink)


def _sample_stamp_layout(seed: int, width: int) -> list[dict[str, object]]:
    """Return the seeded count, bounds, and appearance of every stamp."""
    rng = random.Random(f"{seed}:stamps")
    forced_count = STAMP_OVERRIDES.get("count") if STAMP_OVERRIDES else None
    count = forced_count or rng.choices((1, 2, 3, 4), weights=(30, 55, 12, 3))[0]
    count = max(1, min(4, int(count)))
    first_anchor = rng.choice(_FULLY_VISIBLE_ANCHORS)
    if count == 1:
        anchor_indices = [first_anchor]
    else:
        remaining = [index for index in range(len(_STAMP_ANCHORS)) if index != first_anchor]
        anchor_indices = [first_anchor, *rng.sample(remaining, count - 1)]
    stamps: list[dict[str, object]] = []
    for index in range(count):
        stamp_rng = random.Random(f"{seed}:stamps:{index}")
        options = _stamp_options(stamp_rng)
        angle = stamp_rng.uniform(-18, -3)
        roll = stamp_rng.random()
        if roll < 0.10:
            angle = stamp_rng.uniform(2, 12)
        elif roll < 0.18:
            angle = stamp_rng.uniform(-2, 2)
        scale = stamp_rng.triangular(0.15, 0.21, 0.18)
        if index >= 2:
            scale *= 0.92
        size = max(20, round(width * scale))
        anchor_x, anchor_y = _STAMP_ANCHORS[anchor_indices[index]]
        x = round(width * (anchor_x + stamp_rng.uniform(-0.025, 0.025)))
        y = round(width * (anchor_y + stamp_rng.uniform(-0.025, 0.025)))
        max_bottom = round(width * 0.335)
        y = min(y, max_bottom - round(size * 1.18))
        if index == 0:
            y = max(y, 0)
        stamps.append(
            {
                "x": x,
                "y": y,
                "angle": angle,
                "size": size,
                "noise_index": index,
                **options,
            }
        )
    stamps.sort(key=lambda stamp: abs(float(stamp["angle"])), reverse=True)
    return stamps


def _random_stamps(paper: Image.Image, seed: int, width: int) -> None:
    """Draw the stamped order seals for one receipt."""
    for stamp in _sample_stamp_layout(seed, width):
        _sticker(
            paper,
            x=int(stamp["x"]),
            y=int(stamp["y"]),
            angle=float(stamp["angle"]),
            size=int(stamp["size"]),
            noise=np.random.default_rng(np.random.SeedSequence([seed, int(stamp["noise_index"])])),
            kind=str(stamp["kind"]),
            palette=str(stamp["palette"]),
            stock=str(stamp["stock"]),
            perforated=bool(stamp["perforated"]),
            wear=float(stamp["wear"]),
        )


def _edge_legend(
    paper: Image.Image,
    font_path: Path,
    *,
    side: str = "right",
    message: str = "PLEASE TURN OVER",
    ink: tuple[int, int, int] = _GOLD,
    language: str = "english",
) -> None:
    """Print a repeating legend along one side of the receipt."""
    width, height = paper.size
    font_size = max(7, round(width * 0.034))
    font = ImageFont.truetype(str(font_path), font_size)
    advance = round(font.getlength(message)) + 2 * font_size
    label = Image.new("RGBA", (advance, round(font_size * 1.3)))
    draw = ImageDraw.Draw(label)
    text_kwargs = {"direction": "rtl"} if language == "hebrew" else {}
    draw.text(
        (font_size * 1.4, label.height // 2),
        message,
        font=font,
        anchor="lm",
        fill=ink,
        stroke_width=1,
        stroke_fill=ink,
        **text_kwargs,
    )
    draw.polygon(((1, 2), (font_size - 1, label.height // 2), (1, label.height - 3)), fill=ink)
    if side == "left":
        label = label.transpose(Image.Transpose.ROTATE_90)
        x = max(1, width // 80)
    else:
        label = label.transpose(Image.Transpose.ROTATE_270)
        x = width - label.width - max(2, width // 55)
    for top in range(-label.height // 3, height, label.height):
        paper.paste(label, (x, top), label)


def _asterisks(
    draw: ImageDraw.ImageDraw,
    centers: tuple[float, ...],
    *,
    y: int,
    size: float,
    fill: tuple[int, int, int],
) -> None:
    """Draw six-spoke thermal asterisks with a full-height vertical stroke."""
    for center in centers:
        x = round(center)
        for dx, dy in ((0, 0.5), (0.39, 0.24), (0.39, -0.24)):
            rx, ry = round(size * dx), round(size * dy)
            draw.line((x - rx, y - ry, x + rx, y + ry), fill=fill, width=max(1, round(size * 0.12)))


def decorate_fast_food(
    image: Image.Image,
    *,
    font_path: Path,
    header: bool,
    photographed: bool,
    seed: int,
    stickers: bool,
    edge_print: bool,
    variations: tuple[FastFoodVariation, ...] = (),
    language: str = "english",
) -> Image.Image:
    """Add back printing, the edge legend, and overlapping order-seal stickers."""
    rng = random.Random(seed)
    paper = image.convert("RGB")
    hebrew = language == "hebrew"
    text_kwargs = {"direction": "rtl"} if hebrew else {}
    reverse_rng = random.Random(f"{seed}:reverse-art")
    _reverse_print(
        paper,
        font_path,
        reverse_rng,
        variation_rng=random.Random(f"{seed}:reverse") if "reverse" in variations else None,
        language=language,
    )
    if edge_print and "edge" in variations:
        edge_rng = random.Random(f"{seed}:edge")
        sides = edge_rng.choices(
            ((), ("left",), ("right",), ("left", "right")), weights=(15, 20, 45, 20)
        )[0]
        messages = (
            ("נא להפוך", "ראו גב", "איסוף הזמנות")
            if hebrew
            else ("PLEASE TURN OVER", "SEE REVERSE", "ORDER PICKUP")
        )
        for side in sides:
            _edge_legend(
                paper,
                font_path,
                side=side,
                message=edge_rng.choice(messages),
                ink=edge_rng.choice((_GOLD, (162, 75, 67), (78, 112, 140), (93, 124, 100))),
                language=language,
            )
    elif edge_print:
        _edge_legend(
            paper,
            font_path,
            message="נא להפוך" if hebrew else "PLEASE TURN OVER",
            language=language,
        )
    if photographed:
        paper = _folded_corner(paper, random.Random(seed + 1))
    if header:
        width = paper.width
        draw = ImageDraw.Draw(paper)
        note_font = ImageFont.truetype(str(font_path), max(7, round(width * 0.033)))
        banner_font = ImageFont.truetype(str(font_path), max(8, round(width * 0.056)))
        left, top = round(width * 0.055), round(width * 0.205)
        for stroke in (
            ((0.11, 0.07), (0.13, 0.045), (0.152, 0.023), (0.144, 0.079), (0.127, 0.102)),
            ((0.153, 0.054), (0.196, 0.045), (0.174, 0.082), (0.193, 0.089), (0.207, 0.107)),
            ((0.204, 0.027), (0.241, 0.017), (0.228, 0.043), (0.218, 0.083)),
        ):
            draw.line(
                [(round(x * width), round(y * width)) for x, y in stroke],
                fill=(64, 61, 57),
                width=max(1, width // 360),
            )
        note = "העתק" if hebrew else "DUPLICATE"
        note_x, note_y = round(width * 0.178), round(width * 0.136)
        note_ink = (51, 47, 43)
        draw.text((note_x, note_y), note, font=note_font, anchor="lm", fill=note_ink, **text_kwargs)
        note_end = note_x + note_font.getlength(note) + width * 0.023
        _asterisks(
            draw,
            tuple(width * (0.066 + index * 0.021) for index in range(5))
            + tuple(note_end + width * 0.021 * index for index in range(5)),
            y=note_y,
            size=width * 0.024,
            fill=note_ink,
        )
        draw.rectangle((left, top, round(width * 0.90), round(width * 0.276)), fill=(36, 34, 32))
        banner_y = round(width * 0.241)
        banner_ink = (243, 241, 229)
        banner = "העתק דלפק" if hebrew else "COUNTER COPY"
        draw.text(
            (round(width * 0.215), banner_y),
            banner,
            font=banner_font,
            anchor="lm",
            fill=banner_ink,
            **text_kwargs,
        )
        _asterisks(
            draw,
            tuple(width * center for center in (0.115, 0.158, 0.794, 0.837)),
            y=banner_y,
            size=width * 0.046,
            fill=banner_ink,
        )
    if header and stickers:
        width = paper.width
        if "stamps" in variations:
            _random_stamps(paper, seed, width)
        else:
            sticker_noise = np.random.default_rng(seed)
            _sticker(
                paper,
                x=round(width * 0.47),
                y=-round(width * 0.12),
                angle=rng.uniform(-13, -8),
                size=max(20, round(width * 0.18)),
                noise=sticker_noise,
            )
            _sticker(
                paper,
                x=round(width * 0.52),
                y=round(width * 0.04),
                angle=rng.uniform(-17, -10),
                size=max(20, round(width * 0.18)),
                noise=sticker_noise,
            )
    return paper
