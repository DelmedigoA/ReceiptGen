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

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse

from receiptgen import (
    CameraConfig,
    CameraNoiseConfig,
    LayoutConfig,
    NoiseConfig,
    ReceiptConfig,
)
from receiptgen.generator import generate_receipt
from receiptgen.layout import LayoutPreset

_CATALOG = Path(__file__).resolve().parents[1] / "website" / "public" / "catalog" / "index.html"
_MAX_SEED = 2**32 - 1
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
            noise=NoiseConfig(enabled=noise, seed=seed if noise else None),
            camera=CameraConfig(
                enabled=background,
                noise=CameraNoiseConfig(enabled=camera_noise),
            ),
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    with _RENDER_LOCK:
        receipt = generate_receipt(config, seed=seed)
    if representation == "json":
        return JSONResponse(
            {
                "seed": receipt.seed,
                "noisy": receipt.noisy,
                "rotated": receipt.rotated,
                "wrinkles": receipt.wrinkles,
                "background": receipt.background,
                "layout": receipt.layout.model_dump(mode="json"),
                **receipt.data.as_dict(),
            }
        )
    with BytesIO() as image:
        receipt.image.save(image, format="PNG")
        return Response(image.getvalue(), media_type="image/png")
