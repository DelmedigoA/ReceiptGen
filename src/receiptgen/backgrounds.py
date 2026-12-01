"""Procedural tabletop backgrounds for photo-realistic receipts.

The textures are generated from seeded fractal noise instead of bundled
photographs, so the package stays small and every background is reproducible
from the receipt seed. Wood, fabric, desk, tile, and plain-paper surfaces cover
the tabletop scenes that dominate receipt-photo datasets.
"""

from __future__ import annotations

import math
import random
from enum import StrEnum

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .resources import language_dir

_SURFACES: tuple[BackgroundKind, ...]


class BackgroundKind(StrEnum):
    """Surface placed under a photographed receipt."""

    AUTO = "auto"
    WOOD = "wood"
    LIGHT_WOOD = "light-wood"
    FABRIC = "fabric"
    DESK = "desk"
    TILE = "tile"
    PAPER = "paper"


_SURFACES = (
    BackgroundKind.WOOD,
    BackgroundKind.WOOD,
    BackgroundKind.FABRIC,
    BackgroundKind.DESK,
    BackgroundKind.DESK,
    BackgroundKind.TILE,
)

_WOOD_PALETTES: tuple[tuple[int, int, int], ...] = (
    (112, 76, 48),
    (128, 90, 58),
    (92, 62, 40),
    (156, 116, 74),
    (74, 50, 34),
)

_FABRIC_PALETTES: tuple[tuple[int, int, int], ...] = (
    (52, 66, 88),
    (64, 70, 62),
    (74, 56, 62),
    (44, 48, 58),
    (86, 78, 66),
)


def smooth_noise(
    height: int,
    width: int,
    scale: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """Return smooth value noise in roughly ``[-1, 1]``."""
    small_height = max(2, height // max(2, scale))
    small_width = max(2, width // max(2, scale))
    small = rng.normal(0.0, 1.0, (small_height, small_width)).astype(np.float32)
    resized = Image.fromarray(small, "F").resize((width, height), Image.Resampling.BICUBIC)
    return np.array(resized, dtype=np.float32, copy=True)


def _fractal(
    height: int,
    width: int,
    rng: np.random.Generator,
    *,
    octaves: int = 5,
    scale: int = 48,
) -> np.ndarray:
    """Return normalized fractal noise in ``[0, 1]``."""
    total = np.zeros((height, width), dtype=np.float32)
    amplitude = 1.0
    current = max(2, scale)
    for _ in range(octaves):
        total += amplitude * smooth_noise(height, width, current, rng)
        amplitude *= 0.5
        current = max(2, current // 2)
    total -= float(total.min())
    maximum = float(total.max())
    return total / maximum if maximum > 1e-6 else total


def _wood(size: tuple[int, int], rng: random.Random, *, dark_grain: bool = False) -> Image.Image:
    """Render a varnished wooden tabletop with grain, knots, and planks."""
    width, height = size
    noise = np.random.default_rng(rng.getrandbits(32))
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)

    angle = rng.uniform(0.0, math.pi)
    if dark_grain:
        angle = 0.38 + angle * 0.09
    cos_a, sin_a = math.cos(angle), math.sin(angle)
    across = -xx * sin_a + yy * cos_a
    span = max(width, height)

    warp = 0.10 * smooth_noise(height, width, max(40, span // 8), noise)
    warp += 0.03 * smooth_noise(height, width, 22, noise)
    frequency = rng.uniform(12.0, 24.0)
    phase = across / span * frequency + warp
    wave = np.sin(math.tau * phase)
    band = 0.5 + 0.5 * wave
    latewood = np.exp(-(wave * wave) / 0.01)
    fine_phase = across / span * frequency * rng.uniform(6.0, 10.0) + warp * 2.0
    fine = 0.5 + 0.5 * np.sin(math.tau * fine_phase)
    low = 0.5 + 0.5 * smooth_noise(height, width, 160, noise)
    tone = 0.5 + 0.5 * smooth_noise(height, width, 320, noise)
    pores = smooth_noise(height, width, 7, noise)

    base = np.asarray(rng.choice(_WOOD_PALETTES), dtype=np.float32)
    base *= rng.uniform(0.92, 1.08)
    color = base[None, None, :] * (
        0.78
        + 0.12 * low[..., None]
        + 0.20 * band[..., None]
        + 0.06 * fine[..., None]
        - 0.16 * latewood[..., None]
    )
    color *= (0.94 + 0.12 * tone)[..., None]
    color *= 0.96 + 0.05 * pores[..., None]

    for _ in range(rng.randint(2, 4)):
        knot_x = rng.uniform(0.0, float(width))
        knot_y = rng.uniform(0.0, float(height))
        radius = rng.uniform(0.04, 0.11) * min(width, height)
        distance = np.sqrt((xx - knot_x) ** 2 + (yy - knot_y) ** 2)
        ring = np.exp(-((distance / radius) ** 2)) * (0.5 + 0.5 * np.cos(distance * 0.18))
        color *= 1.0 - 0.25 * ring[..., None]

    if rng.random() < 0.7:
        seam_count = rng.randint(1, 3)
        for index in range(1, seam_count + 1):
            position = index / (seam_count + 1) * span + rng.uniform(-0.02, 0.02) * span
            seam = np.exp(-((across - position) ** 2) / 12.0)
            highlight = np.exp(-((across - position - 4.0) ** 2) / 8.0)
            color *= 1.0 - 0.40 * seam[..., None]
            color += 7.0 * highlight[..., None]

    if dark_grain:
        plank_position = across / span * 3 + 0.18 * warp
        plank_edge = np.abs(plank_position - np.round(plank_position))
        seam = np.exp(-((plank_edge / 0.039) ** 2))
        variation = smooth_noise(height, width, max(7, span // 51), noise)
        color *= (0.89 + 0.09 * variation - 0.41 * seam)[..., None]
        color *= (0.86 + 0.15 * np.sin(math.tau * (phase * 2.5 + warp)))[..., None]

    color += noise.normal(0.0, 3.5, (height, width, 1))
    image = Image.fromarray(np.clip(color, 0, 255).astype(np.uint8), "RGB")
    return image.filter(ImageFilter.GaussianBlur(0.4))


def load_tabletop() -> Image.Image:
    """Load the supplied wood photograph at its original resolution."""
    with Image.open(language_dir("english") / "fast_food" / "art" / "tabletop.png") as photo:
        return photo.convert("RGB")


def _fabric(size: tuple[int, int], rng: random.Random) -> Image.Image:
    """Render a woven tablecloth with folds and fuzz."""
    width, height = size
    noise = np.random.default_rng(rng.getrandbits(32))
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)

    thread = rng.uniform(5.0, 10.0)
    wobble_x = smooth_noise(height, width, 18, noise) * 1.2
    wobble_y = smooth_noise(height, width, 18, noise) * 1.2
    weave = np.sin(math.tau * (xx + wobble_x) / thread) * np.sin(
        math.tau * (yy + wobble_y) / thread
    )
    folds = _fractal(height, width, noise, octaves=4, scale=64) - 0.5
    fine = smooth_noise(height, width, 5, noise)

    base = np.asarray(rng.choice(_FABRIC_PALETTES), dtype=np.float32)
    base *= rng.uniform(0.9, 1.1)
    color = base[None, None, :] * (
        0.78 + 0.52 * folds[..., None] + 0.13 * weave[..., None] + 0.03 * fine[..., None]
    )

    for _ in range(rng.randint(1, 3)):
        position = rng.uniform(0.15, 0.85) * width
        crease = np.exp(-((((xx - position) + 0.22 * (yy - height / 2)) / (0.022 * width)) ** 2))
        color *= 1.0 - 0.10 * crease[..., None]

    color += noise.normal(0.0, 3.0, (height, width, 1))
    image = Image.fromarray(np.clip(color, 0, 255).astype(np.uint8), "RGB")
    return image.filter(ImageFilter.GaussianBlur(0.30))


def _desk(size: tuple[int, int], rng: random.Random) -> Image.Image:
    """Render a matte desk surface with grain, scratches, and dust."""
    width, height = size
    noise = np.random.default_rng(rng.getrandbits(32))

    base = np.asarray(
        rng.choice(((148, 137, 120), (132, 122, 108), (160, 151, 136))),
        dtype=np.float32,
    )
    base *= rng.uniform(0.94, 1.06)
    grain = _fractal(height, width, noise, octaves=5, scale=72)
    tone = _fractal(height, width, noise, octaves=4, scale=220)
    dust = smooth_noise(height, width, 6, noise)
    color = base[None, None, :] * (
        0.82 + 0.20 * grain[..., None] + 0.10 * tone[..., None] + 0.02 * dust[..., None]
    )

    image = Image.fromarray(np.clip(color, 0, 255).astype(np.uint8), "RGB")
    draw = ImageDraw.Draw(image, "RGBA")
    for _ in range(rng.randint(8, 18)):
        x0 = rng.uniform(0.0, float(width))
        y0 = rng.uniform(0.0, float(height))
        x1 = x0 + rng.uniform(-0.35, 0.35) * width
        y1 = y0 + rng.uniform(-0.04, 0.04) * height
        draw.line(
            (x0, y0, x1, y1),
            fill=(70, 60, 50, rng.randint(15, 65)),
            width=rng.randint(1, 2),
        )
    for _ in range(rng.randint(2, 5)):
        cx = rng.uniform(0.0, float(width))
        cy = rng.uniform(0.0, float(height))
        radius = rng.uniform(0.02, 0.08) * min(width, height)
        draw.ellipse(
            (cx - radius, cy - radius, cx + radius, cy + radius),
            fill=(96, 82, 66, rng.randint(8, 22)),
        )
    for _ in range(rng.randint(15, 40)):
        cx = rng.uniform(0.0, float(width))
        cy = rng.uniform(0.0, float(height))
        radius = rng.uniform(0.5, 2.2)
        draw.ellipse(
            (cx, cy, cx + radius, cy + radius),
            fill=(80, 70, 58, rng.randint(20, 60)),
        )
    return image.filter(ImageFilter.GaussianBlur(rng.uniform(0.35, 0.8)))


def _tile(size: tuple[int, int], rng: random.Random) -> Image.Image:
    """Render a kitchen counter with square tiles and grout lines."""
    width, height = size
    noise = np.random.default_rng(rng.getrandbits(32))
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)

    tile = rng.uniform(0.11, 0.18) * min(width, height)
    u = xx / tile
    v = yy / tile
    grout_distance = np.minimum(np.abs(u - np.round(u)), np.abs(v - np.round(v)))
    grout = np.clip(1.0 - grout_distance / 0.024, 0.0, 1.0)
    bevel = np.exp(-(((grout_distance - 0.040) / 0.016) ** 2))

    tile_x = np.floor(u)
    tile_y = np.floor(v)
    hashed = np.sin(tile_x * 12.9898 + tile_y * 78.233) * 43758.5453
    tile_variation = hashed - np.floor(hashed)

    base = np.asarray(
        rng.choice(((188, 178, 162), (172, 166, 154), (198, 188, 172))),
        dtype=np.float32,
    )
    variation = _fractal(height, width, noise, octaves=4, scale=48)
    color = base[None, None, :] * (
        0.84 + 0.14 * variation[..., None] + 0.10 * tile_variation[..., None]
    )
    color *= 1.0 - 0.42 * grout[..., None]
    color += 14.0 * bevel[..., None]
    color += noise.normal(0.0, 4.0, (height, width, 1))

    image = Image.fromarray(np.clip(color, 0, 255).astype(np.uint8), "RGB")
    draw = ImageDraw.Draw(image, "RGBA")
    for _ in range(rng.randint(20, 45)):
        x0 = rng.uniform(0.0, float(width))
        y0 = rng.uniform(0.0, float(height))
        radius = rng.uniform(0.5, 2.0)
        draw.ellipse(
            (x0, y0, x0 + radius, y0 + radius),
            fill=(80, 72, 62, rng.randint(15, 40)),
        )
    return image.filter(ImageFilter.GaussianBlur(rng.uniform(0.2, 0.5)))


def _paper(size: tuple[int, int], rng: random.Random) -> Image.Image:
    """Render a plain paper sheet with fibers and a soft crease."""
    width, height = size
    noise = np.random.default_rng(rng.getrandbits(32))
    _yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)

    base = np.asarray(
        rng.choice(((222, 216, 204), (214, 208, 196), (230, 224, 212))),
        dtype=float,
    )
    fiber = _fractal(height, width, noise, octaves=5, scale=40)
    crease = np.exp(-((xx - width * rng.uniform(0.35, 0.65)) ** 2) / (2 * (width * 0.02) ** 2))
    color = base[None, None, :] * (0.95 + 0.06 * fiber[..., None] - 0.05 * crease[..., None])
    color += noise.normal(0.0, 4.0, (height, width, 1))
    image = Image.fromarray(np.clip(color, 0, 255).astype(np.uint8), "RGB")
    return image.filter(ImageFilter.GaussianBlur(0.35))


def _add_props(image: Image.Image, rng: random.Random) -> Image.Image:
    """Add blurred everyday objects near the frame edges for depth."""
    width, height = image.size
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")
    shortest = min(width, height)

    if rng.random() < 0.5:
        cover_w = int(width * rng.uniform(0.18, 0.32))
        cover_h = int(height * rng.uniform(0.20, 0.36))
        side = rng.choice(("left", "right", "top", "bottom"))
        if side == "left":
            x0 = -cover_w * rng.uniform(0.35, 0.7)
            y0 = rng.uniform(-0.1, 0.7) * height
        elif side == "right":
            x0 = width - cover_w * rng.uniform(0.3, 0.65)
            y0 = rng.uniform(-0.1, 0.7) * height
        elif side == "top":
            x0 = rng.uniform(-0.1, 0.7) * width
            y0 = -cover_h * rng.uniform(0.35, 0.7)
        else:
            x0 = rng.uniform(-0.1, 0.7) * width
            y0 = height - cover_h * rng.uniform(0.3, 0.65)
        notebook = rng.random() < 0.5
        cover = (38, 34, 30, 205) if notebook else (20, 22, 26, 220)
        draw.rounded_rectangle(
            (x0, y0, x0 + cover_w, y0 + cover_h),
            radius=int(shortest * 0.025),
            fill=cover,
        )
        inset = int(shortest * (0.028 if notebook else 0.018))
        if notebook:
            draw.rounded_rectangle(
                (
                    x0 + inset,
                    y0 + inset,
                    x0 + cover_w - inset,
                    y0 + cover_h - inset,
                ),
                radius=int(shortest * 0.018),
                fill=(206, 196, 176, 145),
            )
            for line in range(1, 5):
                line_y = y0 + inset + (cover_h - 2 * inset) * line / 5
                draw.line(
                    (x0 + inset * 2, line_y, x0 + cover_w - inset * 2, line_y),
                    fill=(110, 100, 86, 45),
                    width=1,
                )
        else:
            draw.rounded_rectangle(
                (
                    x0 + inset,
                    y0 + inset,
                    x0 + cover_w - inset,
                    y0 + cover_h - inset,
                ),
                radius=int(shortest * 0.015),
                fill=(12, 14, 18, 225),
            )
            camera = shortest * 0.008
            draw.ellipse(
                (
                    x0 + cover_w * 0.5 - camera,
                    y0 + inset * 1.8,
                    x0 + cover_w * 0.5 + camera,
                    y0 + inset * 1.8 + camera * 2,
                ),
                fill=(60, 66, 74, 170),
            )

    if rng.random() < 0.35:
        radius = shortest * rng.uniform(0.055, 0.095)
        cx = rng.choice((rng.uniform(0.0, 0.18), rng.uniform(0.82, 1.0))) * width
        cy = rng.choice((rng.uniform(0.0, 0.2), rng.uniform(0.8, 1.0))) * height
        handle_side = 1.0 if cx < width / 2 else -1.0
        ceramic = (206, 198, 182, rng.randint(170, 215))
        draw.ellipse(
            (
                cx + handle_side * radius * 0.72 - radius * 0.38,
                cy - radius * 0.38,
                cx + handle_side * radius * 0.72 + radius * 0.38,
                cy + radius * 0.38,
            ),
            outline=ceramic,
            width=max(2, int(radius * 0.20)),
        )
        draw.ellipse(
            (cx - radius, cy - radius, cx + radius, cy + radius),
            fill=ceramic,
        )
        draw.ellipse(
            (cx - radius * 0.82, cy - radius * 0.82, cx + radius * 0.82, cy + radius * 0.82),
            outline=(238, 232, 218, rng.randint(90, 140)),
            width=max(1, int(radius * 0.08)),
        )
        draw.ellipse(
            (cx - radius * 0.68, cy - radius * 0.68, cx + radius * 0.68, cy + radius * 0.68),
            fill=(64, 44, 32, rng.randint(170, 215)),
        )
        draw.ellipse(
            (cx - radius * 0.54, cy - radius * 0.54, cx + radius * 0.54, cy + radius * 0.54),
            fill=(44, 30, 22, rng.randint(150, 190)),
        )

    if rng.random() < 0.35:
        ring_radius = shortest * rng.uniform(0.03, 0.06)
        cx = (
            rng.uniform(0.0, 0.22) * width if rng.random() < 0.5 else rng.uniform(0.78, 1.0) * width
        )
        cy = (
            rng.uniform(0.0, 0.22) * height
            if rng.random() < 0.5
            else rng.uniform(0.78, 1.0) * height
        )
        for offset in (0.0, ring_radius * 0.06):
            draw.ellipse(
                (
                    cx - ring_radius + offset,
                    cy - ring_radius,
                    cx + ring_radius + offset,
                    cy + ring_radius,
                ),
                outline=(96, 68, 42, rng.randint(70, 120)),
                width=max(1, int(ring_radius * 0.10)),
            )

    if rng.random() < 0.30:
        length = shortest * rng.uniform(0.25, 0.45)
        angle = rng.uniform(0.0, math.pi)
        cx = rng.uniform(0.0, 1.0) * width
        cy = rng.uniform(0.0, 1.0) * height
        dx = math.cos(angle) * length / 2
        dy = math.sin(angle) * length / 2
        thickness = max(2, int(shortest * rng.uniform(0.005, 0.009)))
        draw.line(
            (cx - dx, cy - dy, cx + dx, cy + dy),
            fill=(28, 28, 32, rng.randint(80, 135)),
            width=thickness,
        )
        for x, y in ((cx - dx, cy - dy), (cx + dx, cy + dy)):
            draw.ellipse(
                (x - thickness / 2, y - thickness / 2, x + thickness / 2, y + thickness / 2),
                fill=(28, 28, 32, 120),
            )
        highlight = max(1, thickness // 3)
        normal_x = -dy / max(length, 1.0) * thickness * 0.25
        normal_y = dx / max(length, 1.0) * thickness * 0.25
        draw.line(
            (
                cx - dx * 0.9 + normal_x,
                cy - dy * 0.9 + normal_y,
                cx + dx * 0.9 + normal_x,
                cy + dy * 0.9 + normal_y,
            ),
            fill=(150, 146, 138, rng.randint(45, 80)),
            width=highlight,
        )

    overlay = overlay.filter(ImageFilter.GaussianBlur(rng.uniform(2.2, 4.8)))
    return Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")


def make_background(
    kind: BackgroundKind | str,
    size: tuple[int, int],
    rng: random.Random,
    *,
    dark_wood_grain: bool = False,
) -> Image.Image:
    """Generate a seeded tabletop texture of ``size``.

    Args:
        kind: Surface name, or ``"auto"`` to sample one.
        size: Output ``(width, height)`` in pixels.
        rng: Seeded generator controlling the texture.
        dark_wood_grain: Use dark, diagonal plank seams on wooden tabletops.

    Returns:
        An RGB image of exactly ``size``.
    """
    width, height = size
    if width < 1 or height < 1:
        raise ValueError("background size must be positive")

    chosen = BackgroundKind(kind)
    if chosen is BackgroundKind.AUTO:
        chosen = rng.choice(_SURFACES)

    match chosen:
        case BackgroundKind.WOOD:
            image = _wood(size, rng, dark_grain=dark_wood_grain)
        case BackgroundKind.LIGHT_WOOD:
            return load_tabletop().resize(size, Image.Resampling.LANCZOS)
        case BackgroundKind.FABRIC:
            image = _fabric(size, rng)
        case BackgroundKind.TILE:
            image = _tile(size, rng)
        case BackgroundKind.PAPER:
            image = _paper(size, rng)
        case _:
            image = _desk(size, rng)

    image = _add_props(image, rng)
    return image.resize((width, height), Image.Resampling.LANCZOS)
