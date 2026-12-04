"""Serve the registry-backed ReceiptGen preview API.

Run from the repository root with:

    uv run --with fastapi --with uvicorn uvicorn examples.layout_catalog:app --port 8765

For the website, start Vite in a second terminal with ``cd website && npm run dev``.
The catalog is also served directly by this API at ``/catalog``.
"""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from threading import Lock
from typing import Annotated, Literal

from examples.noise_playground import (
    DEFAULT_EFFECTS,
    DEFAULT_NOISE_SEED,
    LOAD_DEFAULTS,
    apply_noise_effects,
    render_noise_playground,
)
from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse

from receiptgen import (
    CameraConfig,
    CameraNoiseConfig,
    LayoutConfig,
    NoiseConfig,
    ReceiptConfig,
    RotationConfig,
)
from receiptgen.generator import generate_receipt
from receiptgen.layout import LayoutPreset
from receiptgen.rendering.background import apply_wood_background
from receiptgen.rendering.noise import apply_camera_noise
from receiptgen.rendering.rotation import apply_rotation
from receiptgen.rendering.wrinkles import apply_wrinkles

_CATALOG = Path(__file__).resolve().parents[1] / "website" / "public" / "catalog" / "index.html"
_NOISE_PLAYGROUND = (
    Path(__file__).resolve().parents[1] / "website" / "public" / "noise-playground.html"
)
_MAX_SEED = 2**32 - 1
_NOISE_SEED_MASK = 0xD3634A3
_ROTATION_SEED_MASK = 0x9E3779B1
_WRINKLES_SEED_MASK = 0xA42C57D1
_RENDER_LOCK = Lock()

app = FastAPI(title="ReceiptGen preview API")


@app.get("/", response_class=RedirectResponse)
def home() -> RedirectResponse:
    """Open the minimal catalog when visiting the API server directly."""
    return RedirectResponse("/catalog/")


@app.get("/catalog", response_class=FileResponse)
@app.get("/catalog/", response_class=FileResponse)
def catalog() -> FileResponse:
    """Serve the same catalog page used by the website's separate route."""
    return FileResponse(_CATALOG, media_type="text/html")


@app.get("/noise-playground", response_class=FileResponse)
@app.get("/noise-playground.html", response_class=FileResponse)
def noise_playground() -> FileResponse:
    """Serve the one-receipt noise settings UI."""
    return FileResponse(_NOISE_PLAYGROUND, media_type="text/html")


@app.get("/api/noise-playground/settings")
def noise_playground_settings() -> dict[str, object]:
    """Return the configured default effects and noise seed."""
    return {
        "effects": DEFAULT_EFFECTS,
        "load_defaults": LOAD_DEFAULTS,
        "noise_seed": DEFAULT_NOISE_SEED,
    }


@app.post("/api/noise-playground/render")
def render_noise_playground_image(settings: dict[str, object]) -> Response:
    """Render one receipt with browser-edited noise settings."""
    try:
        noise_seed = int(settings.get("noise_seed", DEFAULT_NOISE_SEED))
        if not 0 <= noise_seed <= _MAX_SEED:
            raise ValueError(f"Noise seed must be between 0 and {_MAX_SEED}")
        image = render_noise_playground(settings, noise_seed=noise_seed)
    except (TypeError, ValueError, KeyError) as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    with BytesIO() as output:
        image.save(output, format="PNG")
        return Response(output.getvalue(), media_type="image/png")


@app.get("/api/layouts")
def list_layouts() -> list[dict[str, str]]:
    """List every registered layout for the catalog UI."""
    return [
        {
            "id": preset.value,
            "name": " ".join(part.capitalize() for part in preset.value.split("-")),
        }
        for preset in LayoutPreset
    ]


@app.get(
    "/api/receipts/{preset}",
    response_class=Response,
    responses={200: {"content": {"image/png": {}}}},
)
def render_receipt(
    preset: LayoutPreset,
    seed: Annotated[int, Query(ge=0, le=_MAX_SEED)] = 22,
    noise: bool = False,
    background: bool = False,
    camera_noise: bool = False,
    representation: Literal["image", "json"] = "image",
) -> Response:
    """Render a receipt with optional noise, wrinkles, angle, and wood background."""
    try:
        layout = (
            LayoutConfig.infinite()
            if preset is LayoutPreset.INFINITE
            else LayoutConfig(preset=preset)
        )
        config = ReceiptConfig(
            layout=layout,
            noise=NoiseConfig(enabled=False),
            camera=CameraConfig(
                enabled=background and not noise,
                noise=CameraNoiseConfig(enabled=camera_noise and not noise),
            ),
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    with _RENDER_LOCK:
        receipt = generate_receipt(config, seed=seed)
        image = receipt.image
        if noise:
            image = apply_wrinkles(image, seed=seed ^ _WRINKLES_SEED_MASK)
            image = apply_noise_effects(image, DEFAULT_EFFECTS, noise_seed=seed ^ _NOISE_SEED_MASK)
            image = apply_rotation(
                image,
                RotationConfig(enabled=True),
                seed=seed ^ _ROTATION_SEED_MASK,
            )
        if background and noise:
            image = apply_wood_background(image, seed=seed)
            if camera_noise:
                image = apply_camera_noise(
                    image,
                    strength=CameraNoiseConfig().strength,
                    seed=seed ^ _NOISE_SEED_MASK,
                )
    if representation == "json":
        return JSONResponse(
            {
                "seed": receipt.seed,
                "noisy": noise,
                "rotated": noise,
                "wrinkles": noise,
                "background": background,
                "layout": receipt.layout.model_dump(mode="json"),
                **receipt.data.as_dict(),
            }
        )
    with BytesIO() as output:
        image.save(output, format="PNG")
        return Response(output.getvalue(), media_type="image/png")
