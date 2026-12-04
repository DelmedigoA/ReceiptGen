"""Photo-realistic camera pass, the bundled tabletop, and settings."""

from __future__ import annotations

import random

import numpy as np
import pytest
from PIL import Image
from pydantic import ValidationError

from receiptgen import (
    BackgroundKind,
    PhotoConfig,
    apply_photo,
    make_background,
)
from receiptgen.photo import _bend_surface, _PaperFold, _SurfaceShape


def _flat_receipt() -> Image.Image:
    """Return a small grayscale stand-in with text-like dark rows."""
    image = Image.new("L", (240, 320), 255)
    pixels = np.asarray(image).copy()
    for y in range(40, 280, 18):
        pixels[y : y + 4, 30:210] = 20
    return Image.fromarray(pixels, "L")


def test_background_is_fixed_and_exact_size() -> None:
    """The bundled tabletop fills the requested canvas and ignores the seed."""
    first = make_background(BackgroundKind.LIGHT_WOOD, (160, 120), random.Random(7))
    second = make_background("light-wood", (160, 120), random.Random(12))

    assert first.mode == "RGB"
    assert first.size == (160, 120)
    assert first.tobytes() == second.tobytes()


@pytest.mark.parametrize("kind", ["auto", "wood", "fabric", "desk", "tile", "paper"])
def test_procedural_backgrounds_are_rejected(kind: str) -> None:
    """The photo settings and background helper accept only the bundled tabletop."""
    with pytest.raises(ValidationError):
        PhotoConfig(background=kind)
    with pytest.raises(ValueError, match="BackgroundKind"):
        make_background(kind, (120, 90), random.Random(0))


def test_background_rejects_an_empty_canvas() -> None:
    """A non-positive background size fails with an actionable error."""
    with pytest.raises(ValueError, match="positive"):
        make_background(BackgroundKind.LIGHT_WOOD, (0, 120), random.Random(0))


def test_photo_pass_is_deterministic() -> None:
    """The same seed produces the same photograph."""
    config = PhotoConfig(scale=1.0, margin=0.2)

    first = apply_photo(_flat_receipt(), config, seed=11)
    second = apply_photo(_flat_receipt(), config, seed=11)

    assert first.mode == "RGB"
    assert first.size != (240, 320)
    assert first.tobytes() == second.tobytes()


def test_photo_pass_uses_the_configured_seed() -> None:
    """A seed stored in the config is used when no call-time seed is given."""
    config = PhotoConfig(scale=1.0, seed=5)

    first = apply_photo(_flat_receipt(), config)
    second = apply_photo(_flat_receipt(), config)

    assert first.tobytes() == second.tobytes()


def test_disabled_photo_pass_returns_the_input() -> None:
    """Disabling the pass leaves the rendered image untouched."""
    image = _flat_receipt()

    assert apply_photo(image, PhotoConfig(enabled=False), seed=1) is image


def test_photo_pass_ignores_degenerate_images() -> None:
    """A one-pixel image is returned instead of crashing the camera pass."""
    image = Image.new("L", (1, 1), 255)

    assert apply_photo(image, PhotoConfig(), seed=1) is image


def test_photo_pass_changes_paper_color_and_geometry() -> None:
    """The result is a larger, colored scene rather than a flat scan."""
    image = _flat_receipt()

    photo = apply_photo(image, PhotoConfig(scale=1.0), seed=3)

    pixels = np.asarray(photo)
    assert photo.width > image.width
    assert photo.height > image.height
    assert pixels[..., 0].mean() != pixels[..., 2].mean()


def test_photo_settings_are_validated() -> None:
    """Invalid surfaces and out-of-range strengths are rejected."""
    with pytest.raises(ValidationError):
        PhotoConfig(background="marble")
    with pytest.raises(ValidationError):
        PhotoConfig(scale=0.5)
    with pytest.raises(ValidationError):
        PhotoConfig(margin=0.9)
    with pytest.raises(ValidationError):
        PhotoConfig(jpeg_quality=101)
    with pytest.raises(ValidationError):
        PhotoConfig(grain=-1)


def _surface_inputs() -> tuple[Image.Image, _SurfaceShape, _PaperFold]:
    """Return a small receipt, a flat surface shape, and a mid-sheet fold."""
    image = Image.new("L", (120, 320), 255)
    pixels = np.asarray(image).copy()
    for y in range(20, 300, 16):
        pixels[y : y + 5, 16:104] = 25
    paper = Image.fromarray(pixels, "L")
    shape = _SurfaceShape(bend=0.5, flat=0.3, left=1.0, right=1.0, bow=0.0, taper=0.0)
    fold = _PaperFold(height=0.5, strength=1.2, slope=0.0, curve=0.0, sharpness=0.02)
    return paper, shape, fold


def test_flat_surface_returns_the_untouched_paper() -> None:
    """A zero bend with no crease or bow is a no-op with an empty height map."""
    paper, _, _ = _surface_inputs()
    shape = _SurfaceShape(bend=0.0, flat=0.3, left=1.0, right=1.0, bow=0.0, taper=0.0)
    fold = _PaperFold(height=0.95, strength=0.5)

    bent, height_map = _bend_surface(paper, shape, fold, (-0.5, -0.5, 0.7))

    assert bent.size == paper.size
    assert bent.convert("RGBA").tobytes() == paper.convert("RGBA").tobytes()
    assert height_map.getbbox() is None


def test_surface_warp_is_deterministic() -> None:
    """The same paper and surface parameters reproduce the same pixels."""
    paper, shape, fold = _surface_inputs()

    first, first_height = _bend_surface(paper, shape, fold, (-0.5, -0.5, 0.7))
    second, second_height = _bend_surface(paper, shape, fold, (-0.5, -0.5, 0.7))

    assert first.tobytes() == second.tobytes()
    assert first_height.tobytes() == second_height.tobytes()


def test_surface_fold_compresses_the_lifted_panel() -> None:
    """A crease shortens the lifted panel and leaves the flat panel alone."""
    paper, shape, _ = _surface_inputs()
    flat_fold = _PaperFold(height=0.95, strength=0.0)
    creased_fold = _PaperFold(height=0.5, strength=1.35, slope=0.0, curve=0.0, sharpness=0.02)

    flat_bent, _ = _bend_surface(paper, shape, flat_fold, (-0.5, -0.5, 0.7))
    creased_bent, height_map = _bend_surface(paper, shape, creased_fold, (-0.5, -0.5, 0.7))

    assert creased_bent.getbbox() is not None
    creased_span = creased_bent.getbbox()[3] - creased_bent.getbbox()[1]
    flat_span = flat_bent.getbbox()[3] - flat_bent.getbbox()[1]
    assert creased_span <= flat_span

    heights = np.asarray(height_map, dtype=np.float32)
    rows = np.where(heights.max(axis=1) > 0)[0]
    upper = heights[rows[: len(rows) // 4]].max()
    lower = heights[rows[-len(rows) // 4 :]].max()
    assert lower > upper


def test_surface_bend_lifts_the_rolled_edges() -> None:
    """The cross-section is flat in the middle and higher at both edges."""
    paper, _, _ = _surface_inputs()
    surface = _SurfaceShape(bend=0.65, flat=0.25, left=1.1, right=1.1, bow=0.0, taper=0.0)
    fold = _PaperFold(height=0.95, strength=0.0)

    _, height_map = _bend_surface(paper, surface, fold, (-0.5, -0.5, 0.7))
    heights = np.asarray(height_map, dtype=np.float32)
    middle = heights[heights.shape[0] // 2]
    columns = np.where(middle > 0)[0]
    centre = middle[columns[len(columns) // 2]]
    left_edge = middle[columns[: max(1, len(columns) // 10)]].max()
    right_edge = middle[columns[-max(1, len(columns) // 10) :]].max()

    assert left_edge > centre
    assert right_edge > centre


def test_crease_position_avoids_the_pickup_band_and_edges() -> None:
    """Sampled folds move off the pickup number and the cut edges."""
    from receiptgen.photo import _crease_position

    assert _crease_position(0.04) == pytest.approx(0.17)
    assert _crease_position(0.20) == pytest.approx(0.17)
    assert _crease_position(0.30) == pytest.approx(0.35)
    assert _crease_position(0.50) == pytest.approx(0.50)
    assert _crease_position(0.95) == pytest.approx(0.84)


def test_crease_keeps_the_flat_panel_undistorted() -> None:
    """Only the lifted panel moves; the panel touching the table is untouched."""
    paper, _, _ = _surface_inputs()
    shape = _SurfaceShape(bend=0.3, flat=0.3, left=1.0, right=1.0, bow=0.0, taper=0.0)
    flat_fold = _PaperFold(height=0.95, strength=0.0)
    creased_fold = _PaperFold(height=0.5, strength=1.35, slope=0.0, curve=0.0, sharpness=0.02)

    flat_bent, _ = _bend_surface(paper, shape, flat_fold, (-0.5, -0.5, 0.7))
    creased_bent, _ = _bend_surface(paper, shape, creased_fold, (-0.5, -0.5, 0.7))

    assert flat_bent.size == creased_bent.size
    offset = (creased_bent.width - paper.width) // 2
    stop = offset + int(paper.height * 0.4)
    flat_rows = np.asarray(flat_bent.convert("RGB"), dtype=np.int16)[offset:stop]
    creased_rows = np.asarray(creased_bent.convert("RGB"), dtype=np.int16)[offset:stop]
    assert np.abs(flat_rows - creased_rows).max() <= 1

    assert creased_bent.getbbox()[3] < flat_bent.getbbox()[3]
