"""Photo-realistic camera pass for rendered receipts.

A flat receipt is converted to thermal paper, faded, bent in 3D, laid on a
procedural tabletop, shadowed, lit unevenly, and compressed like a phone photo.
The pass is deterministic for a given seed and is deliberately independent of
the scanner-noise stage.

The bend uses a cylindrical height field rather than a simple rotation: each
destination pixel samples the source through a curved surface, and a normal
map darkens the paper where it turns away from the light. This is the same
idea used by SynthDoG's elastic/perspective pipeline and the
``synthetic-receipts-ocr`` degradation pass, implemented here without external
image assets.
"""

from __future__ import annotations

import io
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .backgrounds import BackgroundKind, make_background, smooth_noise
from .config import PhotoConfig
from .rotation import perspective_coefficients


def _as_gray(image: Image.Image) -> Image.Image:
    """Return a grayscale receipt, flattening transparency onto white."""
    if image.mode == "L":
        return image
    if image.mode == "RGBA":
        background = Image.new("RGB", image.size, (255, 255, 255))
        background.paste(image, mask=image.getchannel("A"))
        return background.convert("L")
    return image.convert("L")


def _thermal_fade(gray: Image.Image, rng: random.Random, config: PhotoConfig) -> Image.Image:
    """Fade ink in horizontal bands and low-frequency blotches.

    Thermal printers lose density as the print head cools, which leaves broad
    horizontal bands and patchy areas. The effect is applied to the grayscale
    image before colorization so paper texture stays visible through the ink.
    """
    if config.fade <= 0:
        return gray

    array = np.asarray(gray, dtype=np.float32)
    height, width = array.shape
    noise = np.random.default_rng(rng.getrandbits(32))

    rows = np.arange(height, dtype=np.float32)[:, None] / max(1, height)
    band = 0.5 + 0.5 * np.sin(math.tau * rows * rng.uniform(2.0, 6.5) + rng.uniform(0.0, math.tau))
    band = np.clip((band - 0.25) / 0.75, 0.0, 1.0)

    blotch = smooth_noise(height, width, max(6, min(height, width) // 9), noise)
    blotch -= float(blotch.min())
    maximum = float(blotch.max())
    blotch = blotch / maximum if maximum > 1e-6 else blotch

    streaks = smooth_noise(height, width, max(2, width // 110), noise)
    streaks = 0.5 + 0.5 * np.tanh(streaks * 2.0)

    fade = config.fade * (0.5 * band + 0.38 * blotch + 0.12 * streaks)
    faded = 255.0 - (255.0 - array) * (1.0 - fade)
    return Image.fromarray(np.clip(faded, 0, 255).astype(np.uint8), "L")


def _colorize(gray: Image.Image, rng: random.Random, config: PhotoConfig) -> Image.Image:
    """Map grayscale ink onto warm, slightly fibrous thermal paper."""
    array = np.asarray(gray, dtype=np.float32) / 255.0
    height, width = array.shape
    noise = np.random.default_rng(rng.getrandbits(32))

    paper = np.asarray(
        rng.choice(
            (
                (232, 227, 214),
                (228, 223, 211),
                (236, 231, 219),
                (225, 220, 209),
            )
        ),
        dtype=np.float32,
    )
    paper *= rng.uniform(0.97, 1.03)
    ink = np.asarray((44, 39, 34), dtype=np.float32) * rng.uniform(0.85, 1.15)

    density = np.clip((1.0 - array) * rng.uniform(1.0, 1.08), 0.0, 1.0)
    color = paper - density[..., None] * (paper - ink)

    fiber = smooth_noise(height, width, max(3, min(height, width) // 28), noise)
    mottle = smooth_noise(height, width, max(6, min(height, width) // 10), noise)
    color *= 0.982 + 0.018 * fiber[..., None] + 0.012 * mottle[..., None]
    color += noise.normal(0.0, 1.4, (height, width, 1))
    return Image.fromarray(np.clip(color, 0, 255).astype(np.uint8), "RGB")


def _add_creases(paper: Image.Image, rng: random.Random) -> Image.Image:
    """Add subtle horizontal and vertical fold creases to the paper."""
    if rng.random() < 0.35:
        return paper

    array = np.asarray(paper, dtype=np.float32)
    height, width = array.shape[:2]
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)

    for _ in range(rng.randint(1, 3)):
        position = rng.uniform(0.12, 0.88) * height
        width_px = rng.uniform(0.8, 2.2)
        dark = np.exp(-(((yy - position) / width_px) ** 2))
        light = np.exp(-(((yy - position - width_px * 2.4) / width_px) ** 2))
        array *= 1.0 - 0.055 * dark[..., None]
        array += 7.0 * light[..., None]

    if rng.random() < 0.3:
        position = rng.uniform(0.15, 0.85) * width
        width_px = rng.uniform(0.7, 1.8)
        dark = np.exp(-(((xx - position) / width_px) ** 2))
        array *= 1.0 - 0.045 * dark[..., None]

    return Image.fromarray(np.clip(array, 0, 255).astype(np.uint8), "RGB")


def _add_specks(paper: Image.Image, rng: random.Random) -> Image.Image:
    """Sprinkle a few dust specks and fibers onto the thermal paper."""
    if rng.random() < 0.45:
        return paper

    image = paper.copy()
    draw = ImageDraw.Draw(image, "RGBA")
    width, height = image.size
    for _ in range(rng.randint(8, 28)):
        x = rng.uniform(0.0, float(width))
        y = rng.uniform(0.0, float(height))
        radius = rng.uniform(0.3, 1.5)
        if rng.random() < 0.6:
            color = (58, 48, 38, rng.randint(20, 65))
        else:
            color = (255, 252, 244, rng.randint(30, 80))
        draw.ellipse((x, y, x + radius, y + radius), fill=color)
    return image


def _bilinear(source: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Sample ``source`` at floating-point coordinates with bilinear weights."""
    height, width = source.shape[:2]
    x0 = np.floor(x).astype(np.int32)
    y0 = np.floor(y).astype(np.int32)
    x1 = x0 + 1
    y1 = y0 + 1
    wx = x - x0
    wy = y - y0
    if source.ndim == 3:
        wx = wx[..., None]
        wy = wy[..., None]

    valid = (x0 >= 0) & (x1 < width) & (y0 >= 0) & (y1 < height)
    x0 = np.clip(x0, 0, width - 1)
    x1 = np.clip(x1, 0, width - 1)
    y0 = np.clip(y0, 0, height - 1)
    y1 = np.clip(y1, 0, height - 1)

    top = source[y0, x0] * (1.0 - wx) + source[y0, x1] * wx
    bottom = source[y1, x0] * (1.0 - wx) + source[y1, x1] * wx
    result = top * (1.0 - wy) + bottom * wy
    result[~valid] = 0.0
    return result


def _bend(paper: Image.Image, rng: random.Random, config: PhotoConfig) -> Image.Image:
    """Wrap the receipt around a cylinder and shade the curved surface."""
    if config.bend <= 0:
        return paper.convert("RGBA")

    width, height = paper.size
    padding = int(max(width, height) * (0.04 + 0.06 * config.bend))
    canvas = Image.new("RGBA", (width + 2 * padding, height + 2 * padding), (0, 0, 0, 0))
    canvas.paste(paper.convert("RGBA"), (padding, padding))
    source = np.asarray(canvas, dtype=np.float32)

    canvas_width, canvas_height = canvas.size
    yy, xx = np.mgrid[0:canvas_height, 0:canvas_width].astype(np.float32)
    center_x = canvas_width / 2.0
    center_y = canvas_height / 2.0

    theta_max = 0.35 + 1.25 * config.bend * rng.uniform(0.8, 1.2)
    radius_x = (canvas_width / 2.0) / theta_max
    theta = (xx - center_x) / radius_x
    sample_x = center_x + radius_x * np.sin(theta)

    phi_max = 0.25 + 0.75 * config.bend * rng.uniform(0.8, 1.2)
    radius_y = (canvas_height / 2.0) / phi_max
    phi = (yy - center_y) / radius_y
    sample_y = center_y + radius_y * np.sin(phi)

    wave = rng.uniform(0.004, 0.018) * canvas_height * config.bend
    phase = rng.uniform(0.0, math.tau)
    sample_y += (
        wave
        * np.sin(math.pi * xx / canvas_width * rng.uniform(0.8, 2.2) + phase)
        * (0.35 + 0.65 * yy / canvas_height)
    )
    sample_x += 0.25 * wave * np.sin(math.pi * yy / canvas_height + phase)

    corner_x = rng.choice((0.0, float(canvas_width)))
    corner_y = rng.choice((0.0, float(canvas_height)))
    radial_x = xx - center_x
    radial_y = yy - center_y
    radial_length = np.maximum(np.sqrt(radial_x * radial_x + radial_y * radial_y), 1.0)
    lift = np.exp(
        -(
            ((xx - corner_x) / (0.42 * canvas_width)) ** 2
            + ((yy - corner_y) / (0.32 * canvas_height)) ** 2
        )
    )
    corner_shift = (0.05 + 0.12 * config.bend) * min(canvas_width, canvas_height)
    sample_x += lift * corner_shift * radial_x / radial_length
    sample_y += lift * corner_shift * radial_y / radial_length

    alpha = source[..., 3:4] / 255.0
    premultiplied = np.concatenate((source[..., :3] * alpha, source[..., 3:4]), axis=-1)
    warped = _bilinear(premultiplied, sample_x, sample_y)
    warped_alpha = warped[..., 3:4]
    warped_rgb = warped[..., :3] / np.maximum(warped_alpha / 255.0, 1e-4)

    normal_x = np.sin(theta)
    normal_y = np.sin(phi)
    normal_z = np.cos(theta) * np.cos(phi)
    norm = np.sqrt(normal_x * normal_x + normal_y * normal_y + normal_z * normal_z)
    light_x, light_y, light_z = -0.45, -0.6, 0.68
    light_norm = math.sqrt(light_x * light_x + light_y * light_y + light_z * light_z)
    shade = 0.80 + 0.34 * (
        (normal_x * light_x + normal_y * light_y + normal_z * light_z) / (norm * light_norm)
    )
    shade = np.clip(shade, 0.52, 1.32)
    half_x, half_y, half_z = light_x, light_y, light_z + 1.0
    half_norm = math.sqrt(half_x * half_x + half_y * half_y + half_z * half_z)
    specular = np.clip(
        (normal_x * half_x + normal_y * half_y + normal_z * half_z) / (norm * half_norm),
        0.0,
        1.0,
    )
    shade += 0.10 * specular**6
    shade *= 1.0 - 0.10 * lift

    result = np.concatenate((np.clip(warped_rgb * shade[..., None], 0, 255), warped_alpha), axis=-1)
    return Image.fromarray(np.clip(result, 0, 255).astype(np.uint8), "RGBA")


def _perspective_paper(
    paper: Image.Image,
    rng: random.Random,
    config: PhotoConfig,
) -> Image.Image:
    """Apply a small keystone tilt, as if the phone were held at an angle."""
    if config.bend <= 0:
        return paper

    width, height = paper.size
    padding = int(max(width, height) * 0.10)
    canvas = Image.new("RGBA", (width + 2 * padding, height + 2 * padding), (0, 0, 0, 0))
    canvas.paste(paper, (padding, padding))

    strength = min(width, height) * (0.012 + 0.025 * config.bend) * rng.uniform(0.6, 1.2)
    source = [
        (float(padding), float(padding)),
        (float(padding + width), float(padding)),
        (float(padding + width), float(padding + height)),
        (float(padding), float(padding + height)),
    ]
    destination = [
        (x + rng.uniform(-strength, strength), y + rng.uniform(-strength, strength))
        for x, y in source
    ]
    coefficients = perspective_coefficients(destination, source)
    return canvas.transform(
        canvas.size,
        Image.Transform.PERSPECTIVE,
        coefficients,
        resample=Image.Resampling.BICUBIC,
        fillcolor=(0, 0, 0, 0),
    )


def _rotate_paper(paper: Image.Image, rng: random.Random) -> Image.Image:
    """Apply a small in-plane camera roll to the bent receipt."""
    angle = rng.uniform(-2.2, 2.2)
    if abs(angle) < 0.25:
        return paper
    return paper.rotate(
        angle,
        resample=Image.Resampling.BICUBIC,
        expand=True,
        fillcolor=(0, 0, 0, 0),
    )


def _shadow_mask(
    alpha: Image.Image,
    size: tuple[int, int],
    position: tuple[int, int],
    offset: tuple[int, int],
    blur: float,
) -> np.ndarray:
    """Return a full-scene shadow mask from the paper alpha channel."""
    mask = Image.new("L", size, 0)
    mask.paste(alpha, (position[0] + offset[0], position[1] + offset[1]))
    mask = mask.filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(mask, dtype=np.float32) / 255.0


def _composite(
    paper: Image.Image,
    rng: random.Random,
    config: PhotoConfig,
) -> Image.Image:
    """Place the receipt on a tabletop with contact and ambient shadows."""
    width, height = paper.size
    margin = config.margin * rng.uniform(0.85, 1.2)
    background_width = int(width * (1.0 + 2.0 * margin))
    background_height = int(height * (1.0 + 2.0 * margin))
    kind = BackgroundKind(config.background)
    background = make_background(kind, (background_width, background_height), rng)

    jitter_x = max(1, int(width * 0.012))
    jitter_y = max(1, int(height * 0.012))
    position = (
        (background_width - width) // 2 + rng.randint(-jitter_x, jitter_x),
        (background_height - height) // 2 + rng.randint(-jitter_y, jitter_y),
    )

    alpha = paper.getchannel("A")
    contact = _shadow_mask(
        alpha,
        (background_width, background_height),
        position,
        (rng.randint(-5, 5), rng.randint(2, 8)),
        rng.uniform(2.5, 6.0),
    )
    cast = _shadow_mask(
        alpha,
        (background_width, background_height),
        position,
        (rng.randint(-30, 30), rng.randint(14, 38)),
        rng.uniform(9.0, 20.0),
    )
    ambient = _shadow_mask(
        alpha,
        (background_width, background_height),
        position,
        (rng.randint(-20, 20), rng.randint(15, 35)),
        rng.uniform(28.0, 55.0),
    )
    shadow = np.clip(0.78 * contact + 0.48 * cast + 0.32 * ambient, 0.0, 1.0)
    shadow *= config.shadow
    shadow_tint = np.asarray((1.0, 1.0, 1.06), dtype=np.float32)

    scene = np.asarray(background, dtype=np.float32)
    scene *= 1.0 - shadow[..., None] * shadow_tint

    receipt = np.asarray(paper, dtype=np.float32)
    paper_alpha = receipt[..., 3:4] / 255.0
    left, top = position
    region = scene[top : top + height, left : left + width]
    region[:] = region * (1.0 - paper_alpha) + receipt[..., :3] * paper_alpha
    return Image.fromarray(np.clip(scene, 0, 255).astype(np.uint8), "RGB")


def _light(scene: Image.Image, rng: random.Random, config: PhotoConfig) -> Image.Image:
    """Apply directional light, vignette, a flash highlight, and color cast."""
    array = np.asarray(scene, dtype=np.float32)
    height, width = array.shape[:2]
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    gx = xx / width * 2.0 - 1.0
    gy = yy / height * 2.0 - 1.0

    strength = config.lighting * rng.uniform(0.6, 1.25)
    angle = rng.uniform(0.0, math.tau)
    gradient = 1.0 + strength * (math.cos(angle) * gx + math.sin(angle) * gy)
    vignette = 1.0 - config.lighting * rng.uniform(0.35, 0.8) * (gx * gx + gy * gy) / 2.0
    array *= (gradient * vignette)[..., None]

    if rng.random() < 0.7:
        center_x = rng.uniform(0.18, 0.82) * width
        center_y = rng.uniform(0.08, 0.5) * height
        spread_x = rng.uniform(0.25, 0.55) * width
        spread_y = rng.uniform(0.16, 0.38) * height
        flash = np.exp(-(((xx - center_x) / spread_x) ** 2 + ((yy - center_y) / spread_y) ** 2))
        array += flash[..., None] * np.asarray((26, 22, 16), dtype=np.float32) * config.lighting

    if rng.random() < 0.45:
        start = rng.uniform(0.0, 0.5)
        band_width = rng.uniform(0.12, 0.32)
        band = np.clip((xx / width - start) / band_width, 0.0, 1.0)
        band = np.sin(band * math.pi) ** 2
        array *= 1.0 - rng.uniform(0.06, 0.16) * config.lighting * band[..., None]

    warm = rng.uniform(-0.07, 0.11)
    array[..., 0] *= 1.0 + warm
    array[..., 2] *= 1.0 - warm
    array += np.random.default_rng(rng.getrandbits(32)).normal(
        0.0,
        config.grain,
        array.shape,
    )
    return Image.fromarray(np.clip(array, 0, 255).astype(np.uint8), "RGB")


def _finish(image: Image.Image, rng: random.Random, config: PhotoConfig) -> Image.Image:
    """Add camera blur and a JPEG compression pass."""
    if config.blur > 0:
        image = image.filter(ImageFilter.GaussianBlur(config.blur * rng.uniform(0.6, 1.3)))

    buffer = io.BytesIO()
    image.save(
        buffer,
        format="JPEG",
        quality=config.jpeg_quality,
        subsampling=1,
        optimize=False,
    )
    buffer.seek(0)
    with Image.open(buffer) as compressed:
        return compressed.convert("RGB")


def apply_photo(
    image: Image.Image,
    config: PhotoConfig | None = None,
    *,
    seed: int | None = None,
) -> Image.Image:
    """Turn a flat receipt into a seeded photo of a receipt on a table.

    Args:
        image: Rendered receipt, usually grayscale.
        config: Photo settings. Defaults to enabled with an automatic surface.
        seed: Seed for the camera pass. When omitted, ``config.seed`` is used
            if set, otherwise fresh randomness is used.

    Returns:
        An RGB photo. The input is returned unchanged when the pass is
        disabled or the image is empty.
    """
    config = config or PhotoConfig()
    if not config.enabled or image.width < 2 or image.height < 2:
        return image

    seed = config.seed if seed is None else seed
    rng = random.Random(seed)

    gray = _as_gray(image)
    if config.scale != 1.0:
        target = (
            max(2, int(gray.width * config.scale)),
            max(2, int(gray.height * config.scale)),
        )
        gray = gray.resize(target, Image.Resampling.LANCZOS)

    gray = _thermal_fade(gray, rng, config)
    paper = _colorize(gray, rng, config)
    paper = _add_creases(paper, rng)
    paper = _add_specks(paper, rng)
    bent = _bend(paper, rng, config)
    bent = _perspective_paper(bent, rng, config)
    bent = _rotate_paper(bent, rng)
    scene = _composite(bent, rng, config)
    lit = _light(scene, rng, config)
    return _finish(lit, rng, config)
