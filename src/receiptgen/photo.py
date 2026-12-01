"""Photo-realistic camera pass for rendered receipts.

A flat receipt is converted to thermal paper, faded, bent in 3D, laid on a
light-wood tabletop, shadowed, lit unevenly, and compressed like a phone photo.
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
from collections.abc import Callable
from typing import NamedTuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .backgrounds import load_tabletop, make_worn_tabletop, smooth_noise
from .config import FastFoodVariation, PhotoConfig
from .fast_food_art import FOLD_HEIGHT
from .rotation import perspective_coefficients


class _PaperFold(NamedTuple):
    """Vertical position, signed strength, and slope of the middle bend."""

    height: float = FOLD_HEIGHT
    strength: float = 1.0
    slope: float = 0.070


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


def _colorize(
    gray: Image.Image, rng: random.Random, config: PhotoConfig, *, cool_paper: bool = False
) -> Image.Image:
    """Map grayscale ink onto warm, slightly fibrous thermal paper."""
    array = np.asarray(gray, dtype=np.float32) / 255.0
    height, width = array.shape
    noise = np.random.default_rng(rng.getrandbits(32))

    palette = (
        ((221, 223, 222), (216, 220, 220), (225, 228, 226), (218, 221, 220))
        if cool_paper
        else ((232, 227, 214), (228, 223, 211), (236, 231, 219), (225, 220, 209))
    )
    paper = np.asarray(rng.choice(palette), dtype=np.float32)
    paper *= rng.uniform(0.97, 1.03)
    ink = np.asarray((44, 39, 34), dtype=np.float32) * rng.uniform(0.85, 1.15)

    density = np.clip((1.0 - array) * rng.uniform(1.0, 1.08), 0.0, 1.0)
    color = paper - density[..., None] * (paper - ink)

    if cool_paper:
        color *= 0.982
        color += noise.normal(0.0, 1.0, (height, width, 1))
    else:
        fiber = smooth_noise(height, width, max(3, min(height, width) // 28), noise)
        mottle = smooth_noise(height, width, max(6, min(height, width) // 10), noise)
        color *= 0.982 + 0.018 * fiber[..., None] + 0.012 * mottle[..., None]
        color += noise.normal(0.0, 1.4, (height, width, 1))
    return Image.fromarray(np.clip(color, 0, 255).astype(np.uint8), "RGB")


def _add_creases(paper: Image.Image, rng: random.Random, *, horizontal: bool = True) -> Image.Image:
    """Add subtle horizontal and vertical fold creases to the paper."""
    if rng.random() < 0.35:
        return paper

    array = np.asarray(paper, dtype=np.float32)
    height, width = array.shape[:2]
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)

    for _ in range(rng.randint(1, 3)):
        position = rng.uniform(0.12, 0.88) * height
        width_px = rng.uniform(0.8, 2.2)
        if not horizontal:
            continue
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


def _bend(
    paper: Image.Image,
    rng: random.Random,
    config: PhotoConfig,
    *,
    middle_fold: _PaperFold | None = None,
    bend_amount: float | None = None,
    paper_folds: tuple[_PaperFold, ...] = (),
) -> Image.Image:
    """Wrap the receipt around a cylinder and shade the curved surface."""
    varied_bend = bend_amount is not None
    bend = config.bend if bend_amount is None else bend_amount
    if bend <= 0:
        return paper.convert("RGBA")

    width, height = paper.size
    padding = int(max(width, height) * (0.04 + 0.06 * bend))
    canvas = Image.new("RGBA", (width + 2 * padding, height + 2 * padding), (0, 0, 0, 0))
    canvas.paste(paper.convert("RGBA"), (padding, padding))
    source = np.asarray(canvas, dtype=np.float32)

    canvas_width, canvas_height = canvas.size
    yy, xx = np.mgrid[0:canvas_height, 0:canvas_width].astype(np.float32)
    center_x = canvas_width / 2.0
    center_y = canvas_height / 2.0

    theta_max = (
        bend * (0.35 + 1.25 * rng.uniform(0.8, 1.2))
        if varied_bend
        else 0.35 + 1.25 * bend * rng.uniform(0.8, 1.2)
    )
    radius_x = (canvas_width / 2.0) / theta_max
    theta = (xx - center_x) / radius_x
    sample_x = center_x + radius_x * np.sin(theta)

    phi_max = (
        bend * (0.25 + 0.75 * rng.uniform(0.8, 1.2))
        if varied_bend
        else 0.25 + 0.75 * bend * rng.uniform(0.8, 1.2)
    )
    radius_y = (canvas_height / 2.0) / phi_max
    phi = (yy - center_y) / radius_y
    sample_y = center_y + radius_y * np.sin(phi)

    wave = rng.uniform(0.004, 0.018) * canvas_height * bend
    phase = rng.uniform(0.0, math.tau)
    sample_y += (
        wave
        * np.sin(math.pi * xx / canvas_width * rng.uniform(0.8, 2.2) + phase)
        * (0.35 + 0.65 * yy / canvas_height)
    )
    sample_x += 0.25 * wave * np.sin(math.pi * yy / canvas_height + phase)
    if middle_fold is not None:
        across = np.clip((xx - padding) / width, 0, 1)
        ridge = (
            padding
            + height * middle_fold.height
            + width * (middle_fold.slope * across - 0.026 * across**2)
        )
        fold = (yy - ridge) / width
        roll = 0.5 + 0.5 * np.tanh(fold / 0.13)
        taper = np.exp(-((fold / 0.36) ** 2))
        fold_bend = bend * middle_fold.strength
        sample_x += width * fold_bend * (0.13 - 0.15 * across) * roll * taper
        sample_y -= width * fold_bend * 0.09 * taper

    # A fold lifts the edge and changes the surface normal on either side.
    # Derive both the displacement and the highlight from the same ridge.
    fold_shade = None
    if paper_folds:
        across = (xx - padding) / width - 0.5
        fold_shade = np.ones_like(xx)
        for crease in paper_folds:
            ridge_y = padding + height * crease.height + width * crease.slope * across
            distance = (yy - ridge_y) / width
            strength = bend * crease.strength
            lift = np.exp(-np.abs(distance) / 0.092)
            sample_y -= width * 0.028 * strength * lift
            sample_x += width * 0.055 * across * strength * lift
            # A soft shadow below the peak, with a narrower lit lip above it.
            fold_shade += strength * (
                0.14 * np.exp(-(((distance + 0.014) / 0.030) ** 2))
                - 0.26 * np.exp(-(((distance - 0.021) / 0.060) ** 2))
            )

        # The lower corner lifts along a diagonal seam. Warp the silhouette
        # and the print together, with a soft shadow on the raised flap.
        side = rng.choice((-1, 1))
        corner_distance = (0.5 - side * across) + 0.80 * (padding + height - yy) / width
        flap = np.clip(1.0 - corner_distance / 0.28, 0.0, 1.0)
        sample_x += side * width * bend * 0.10 * flap**2
        sample_y += width * bend * 0.20 * flap**2
        fold_shade -= bend * 0.31 * flap
        fold_shade += bend * 0.08 * np.exp(-(((corner_distance - 0.27) / 0.033) ** 2))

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
    corner_shift = (bend * (0.05 + 0.12 * bend) if varied_bend else 0.05 + 0.12 * bend) * min(
        canvas_width, canvas_height
    )
    sample_x += lift * corner_shift * radial_x / radial_length
    sample_y += lift * corner_shift * radial_y / radial_length

    alpha = source[..., 3:4] / 255.0
    premultiplied = np.concatenate((source[..., :3] * alpha, source[..., 3:4]), axis=-1)
    warped = _bilinear(premultiplied, sample_x, sample_y)
    warped_alpha = warped[..., 3:4]
    warped_rgb = warped[..., :3] / np.maximum(warped_alpha / 255.0, 1e-4)

    if middle_fold is not None:
        highlight = np.exp(-(((fold + 0.065) / 0.12) ** 2))
        shadow_width = np.where(fold < 0.10, 0.105, 0.36)
        shadow = np.exp(-(((fold - 0.10) / shadow_width) ** 2))
        shade = 1.0 - 0.047 * lift
        shade += fold_bend * (0.14 * highlight - (0.32 + 0.09 * across) * shadow)
    else:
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

    if fold_shade is not None:
        shade *= fold_shade

    result = np.concatenate((np.clip(warped_rgb * shade[..., None], 0, 255), warped_alpha), axis=-1)
    return Image.fromarray(np.clip(result, 0, 255).astype(np.uint8), "RGBA")


def _perspective_paper(
    paper: Image.Image,
    rng: random.Random,
    config: PhotoConfig,
    *,
    tapered: bool = False,
    pose_rng: random.Random | None = None,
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
    if tapered:
        left, right = paper.getbbox()[::2]
        span = right - left
        offsets = (0.12, -0.025, 0.018, -0.065)
        if pose_rng is not None:
            taper = pose_rng.uniform(-0.12, 0.12)
            shear = pose_rng.uniform(-0.055, 0.055)
            offsets = (taper + shear, -taper + shear, taper - shear, -taper - shear)
        destination = [
            (x + span * offset * config.bend / 0.33, y)
            for (x, y), offset in zip(destination, offsets, strict=True)
        ]
    coefficients = perspective_coefficients(destination, source)
    return canvas.transform(
        canvas.size,
        Image.Transform.PERSPECTIVE,
        coefficients,
        resample=Image.Resampling.BICUBIC,
        fillcolor=(0, 0, 0, 0),
    )


def _rotate_paper(
    paper: Image.Image,
    rng: random.Random,
    *,
    upright: bool = False,
    pose_rng: random.Random | None = None,
    angle: float | None = None,
) -> Image.Image:
    """Apply a small in-plane camera roll to the bent receipt."""
    if angle is None:
        angle = rng.uniform(-1.15, 0.45) if upright else rng.uniform(-2.2, 2.2)
    if pose_rng is not None:
        angle = (
            pose_rng.triangular(-2.5, 2.5, 0.0)
            if pose_rng.random() < 0.82
            else pose_rng.uniform(-11.0, 11.0)
        )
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
    *,
    middle_fold: _PaperFold,
    bend_amount: float | None = None,
    frame_aspect: float | None = None,
    produce_frame: bool = False,
    crop_to_paper: bool = False,
    surface_rng: random.Random | None = None,
    shadow_rng: random.Random | None = None,
) -> Image.Image:
    """Place the receipt on a tabletop with contact and ambient shadows."""
    width, height = paper.size
    margin = config.margin * rng.uniform(0.85, 1.2)
    background_width = int(width * (1.0 + 2.0 * margin))
    background_height = int(height * (1.0 + 2.0 * margin))
    portrait = frame_aspect is not None or produce_frame
    if produce_frame:
        # Frame the paper proportionally even when the number of items changes.
        background_width = width + 2 * max(2, round(width * config.margin * 1.8))
        background_height = height + 2 * max(2, round(height * config.margin * 0.22))
        surface_size = (max(2, round(1024 * background_width / background_height)), 1024)
        background = (
            load_tabletop().resize(surface_size, Image.Resampling.LANCZOS)
            if "background" in config.model_fields_set
            else make_worn_tabletop(surface_size, surface_rng or rng)
        )
    else:
        if frame_aspect is not None:
            background_height = height + max(2, round(height * margin * 0.36))
            background_width = max(background_width, round(background_height * frame_aspect))
        background = load_tabletop()
    if surface_rng is not None and not produce_frame:
        zoom = surface_rng.uniform(1.10, 1.42)
        crop_width, crop_height = background.width / zoom, background.height / zoom
        left = surface_rng.uniform(0, background.width - crop_width)
        top = surface_rng.uniform(0, background.height - crop_height)
        background = background.resize(
            background.size,
            Image.Resampling.LANCZOS,
            box=(left, top, left + crop_width, top + crop_height),
        )
    fit = min(background.width / background_width, background.height / background_height)
    width, height = max(1, round(width * fit)), max(1, round(height * fit))
    paper = paper.resize((width, height), Image.Resampling.LANCZOS)
    background_width, background_height = background.size

    jitter_x = max(1, int(width * 0.012))
    jitter_y = max(1, int(height * 0.012))
    if portrait:
        jitter_y = min(jitter_y, (background_height - height) // 2)
    position = (
        (background_width - width) // 2 + rng.randint(-jitter_x, jitter_x),
        (background_height - height) // 2 + rng.randint(-jitter_y, jitter_y),
    )
    if frame_aspect is not None:
        position = (max(0, position[0] - round(background_width * 0.038)), position[1])

    position = (
        min(max(0, position[0]), background_width - width),
        min(max(0, position[1]), background_height - height),
    )

    alpha = paper.getchannel("A")
    contact_offset = (rng.randint(-5, 5), rng.randint(2, 8))
    contact_blur = rng.uniform(2.5, 6.0)
    cast_offset = (rng.randint(-30, 30), rng.randint(14, 38))
    cast_blur = rng.uniform(9.0, 20.0)
    ambient_offset = (rng.randint(-20, 20), rng.randint(15, 35))
    ambient_blur = rng.uniform(28.0, 55.0)
    if portrait:
        # Upper-left light casts a wider, softer shadow below the raised bend.
        contact_offset = (round(width * 0.004), round(width * 0.006))
        contact_blur = max(1.0, width * 0.005)
        cast_offset = (round(width * 0.021), round(width * 0.032))
        cast_blur = max(2.0, width * 0.025)
        ambient_offset = (round(width * 0.009), round(width * 0.016))
        ambient_blur = max(3.0, width * 0.054)

    shadow_strength = config.shadow
    if shadow_rng is not None:
        direction = shadow_rng.triangular(-1.50, 1.50, 0.0)
        cos_angle, sin_angle = math.cos(direction), math.sin(direction)
        reach = shadow_rng.uniform(0.8, 1.45)

        def rotate_offset(offset: tuple[int, int]) -> tuple[int, int]:
            x, y = offset
            return (
                round(reach * (x * cos_angle - y * sin_angle)),
                round(reach * (x * sin_angle + y * cos_angle)),
            )

        contact_offset = rotate_offset(contact_offset)
        cast_offset = rotate_offset(cast_offset)
        ambient_offset = rotate_offset(ambient_offset)
        softness = shadow_rng.uniform(0.75, 1.45)
        contact_blur *= softness
        cast_blur *= softness
        ambient_blur *= softness
        shadow_strength = min(1.0, shadow_strength * shadow_rng.uniform(0.65, 1.55))

    background_size = (background_width, background_height)
    contact = _shadow_mask(alpha, background_size, position, contact_offset, contact_blur)
    cast = _shadow_mask(alpha, background_size, position, cast_offset, cast_blur)
    ambient = _shadow_mask(alpha, background_size, position, ambient_offset, ambient_blur)
    if not portrait:
        shadow = 0.78 * contact + 0.48 * cast + 0.32 * ambient
    else:
        distance = np.arange(background_height) - (position[1] + height * middle_fold.height)
        lift = np.exp(-(((distance - width * 0.10) / (width * 0.33)) ** 2))[:, None]
        bend = config.bend if bend_amount is None else bend_amount
        lift *= min(1.0, bend * abs(middle_fold.strength) / 0.33)
        shadow = (0.68 - 0.29 * lift) * contact + (0.23 + 0.58 * lift) * cast + 0.24 * ambient
    shadow = np.clip(shadow, 0.0, 1.0)
    shadow *= shadow_strength
    shadow_tint = np.asarray((1.0, 1.0, 1.06), dtype=np.float32)

    scene = np.asarray(background, dtype=np.float32)
    scene *= 1.0 - shadow[..., None] * shadow_tint

    receipt = np.asarray(paper, dtype=np.float32)
    paper_alpha = receipt[..., 3:4] / 255.0
    left, top = position
    region = scene[top : top + height, left : left + width]
    region[:] = region * (1.0 - paper_alpha) + receipt[..., :3] * paper_alpha
    if crop_to_paper and (bounds := alpha.getbbox()):
        x0, y0, x1, y1 = bounds
        pad = max(2, round((x1 - x0) * config.margin))
        scene = scene[
            max(0, top + y0 - pad) : min(background_height, top + y1 + pad),
            max(0, left + x0 - pad) : min(background_width, left + x1 + pad),
        ]
    return Image.fromarray(np.clip(scene, 0, 255).astype(np.uint8), "RGB")


def _retail_light(paper: Image.Image, rng: random.Random, strength: float) -> Image.Image:
    """Project a broad Augraphy light gradient over the paper, preserving the ink."""
    if strength == 0:
        return paper
    from augraphy import LightingGradient
    from numba import config as numba_config

    # The field is low frequency. Bound Augraphy's padded working canvas even
    # for long baskets, then interpolate the light at the photograph's size.
    size = (
        max(9, round(192 * paper.width / max(paper.size))),
        max(9, round(192 * paper.height / max(paper.size))),
    )
    gradient = LightingGradient(numba_jit=int(not numba_config.DISABLE_JIT))
    mask = gradient.generate_parallel_light_mask(
        size,
        position=(round(size[0] * 0.24), round(size[1] * rng.uniform(0.05, 0.15))),
        direction=rng.randint(-14, 14),
        max_brightness=184,
        min_brightness=16,
    )
    field = (
        np.asarray(
            Image.fromarray(mask).resize(paper.size, Image.Resampling.BILINEAR), dtype=np.float32
        )
        / 255
    )
    exposure = 1 - strength * (0.30 + 0.90 * (1 - field))
    return Image.fromarray((np.asarray(paper) * exposure[..., None]).astype(np.uint8))


def _light(
    scene: Image.Image, rng: random.Random, config: PhotoConfig, *, neutral: bool = False
) -> Image.Image:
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

    warm = rng.uniform(-0.023, 0.023) if neutral else rng.uniform(-0.07, 0.11)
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
    return _apply_photo(image, config or PhotoConfig(), seed=seed)


def _apply_photo(
    image: Image.Image,
    config: PhotoConfig,
    *,
    seed: int | None,
    decorate: Callable[[Image.Image], Image.Image] | None = None,
    paper_noise: Callable[[Image.Image], Image.Image] | None = None,
    frame_aspect: float | None = None,
    restaurant_frame: bool = False,
    produce_frame: bool = False,
    retail_paper: bool = False,
    variations: tuple[FastFoodVariation, ...] = (),
) -> Image.Image:
    """Apply camera effects, optionally placing artwork on the paper before warping."""
    if not config.enabled or image.width < 2 or image.height < 2:
        return image

    seed = config.seed if seed is None else seed
    rng = random.Random(seed)
    if (variations or produce_frame or retail_paper) and seed is None:
        seed = rng.getrandbits(64)

    def stage_rng(stage: str) -> random.Random:
        """Use independent camera stages for produce and preserve other presets' draws."""
        if retail_paper:
            return random.Random(f"{seed}:retail-photo:{stage}")
        return random.Random(f"{seed}:produce-photo:{stage}") if produce_frame else rng

    perspective_rng = random.Random(f"{seed}:angle:perspective") if "angle" in variations else None
    rotation_rng = random.Random(f"{seed}:angle:rotation") if "angle" in variations else None

    gray = _as_gray(image)
    if config.scale != 1.0:
        target = (
            max(2, int(gray.width * config.scale)),
            max(2, int(gray.height * config.scale)),
        )
        gray = gray.resize(target, Image.Resampling.LANCZOS)

    gray = _thermal_fade(gray, stage_rng("fade"), config)
    tight_portrait = frame_aspect is not None or produce_frame
    paper = _colorize(gray, stage_rng("paper"), config, cool_paper=tight_portrait or retail_paper)
    if not retail_paper:
        paper = _add_creases(paper, stage_rng("creases"), horizontal=not tight_portrait)
    paper = _add_specks(paper, stage_rng("specks"))
    if decorate is not None:
        paper = decorate(paper)
    if paper_noise is not None:
        paper = paper_noise(paper)
    fold = _PaperFold()
    bend_amount = None
    paper_folds = ()
    if retail_paper:
        fold_rng = stage_rng("fold")
        paper_folds = tuple(
            _PaperFold(
                height=level + fold_rng.uniform(-0.026, 0.026),
                strength=fold_rng.uniform(0.76, 1.25),
                slope=fold_rng.uniform(-0.07, 0.07),
            )
            for level in (0.23, 0.46, 0.72)
        )
        bend_amount = config.bend
    elif produce_frame:
        fold_rng = stage_rng("fold")
        fold = _PaperFold(
            height=fold_rng.uniform(0.43, 0.56),
            strength=fold_rng.uniform(0.45, 0.72),
            slope=fold_rng.uniform(-0.028, 0.028),
        )
        bend_amount = config.bend
    elif "bend" in variations:
        fold_rng = random.Random(f"{seed}:bend")
        fold = _PaperFold(
            height=fold_rng.uniform(0.01, 0.99),
            strength=fold_rng.uniform(0.05, 1.45) * fold_rng.choice((-1, 1)),
            slope=fold_rng.uniform(-0.16, 0.16),
        )
        bend_amount = (
            fold_rng.uniform(0.0, 0.07)
            if fold_rng.random() < 0.20
            else fold_rng.uniform(0.13, 0.72)
        )
    bent = _bend(
        paper,
        stage_rng("bend"),
        config,
        middle_fold=fold if tight_portrait and not restaurant_frame else None,
        paper_folds=paper_folds,
        bend_amount=bend_amount,
    )
    bent = _perspective_paper(
        bent,
        stage_rng("perspective"),
        config,
        tapered=tight_portrait and not produce_frame,
        pose_rng=perspective_rng,
    )
    roll_rng = stage_rng("roll")
    bent = _rotate_paper(
        bent,
        roll_rng,
        upright=tight_portrait or retail_paper,
        pose_rng=rotation_rng,
        angle=roll_rng.uniform(0.6, 2.6) if produce_frame else None,
    )
    if tight_portrait:
        # Discard the transparent working border before framing the photograph.
        bent = bent.crop(bent.getbbox())
    alpha = bent.getchannel("A")
    if retail_paper:
        lit_paper = _retail_light(bent.convert("RGB"), stage_rng("light"), config.lighting)
    else:
        lit_paper = _light(bent.convert("RGB"), stage_rng("light"), config, neutral=tight_portrait)
    bent = _finish(lit_paper, stage_rng("finish"), config)
    bent.putalpha(alpha)
    surface_rng = None
    if produce_frame:
        surface_rng = stage_rng("tabletop")
    elif "background" in variations:
        surface_rng = random.Random(f"{seed}:background")
    return _composite(
        bent,
        stage_rng("framing"),
        config,
        frame_aspect=frame_aspect,
        produce_frame=produce_frame,
        middle_fold=fold,
        bend_amount=bend_amount,
        crop_to_paper=retail_paper,
        surface_rng=surface_rng,
        shadow_rng=random.Random(f"{seed}:shadow") if "shadow" in variations else None,
    )
