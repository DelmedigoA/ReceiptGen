# ReceiptGen

ReceiptGen creates seeded, synthetic receipt images and matching JSON data. The
current release renders English receipts as standalone document images. Each
seed reproduces the same layout, transaction, and image.

## Install

```sh
uv sync
```

## Generate a receipt

```sh
uv run receiptgen --help
uv run receiptgen --layout retail --seed 24 --no-noise \
  --json -o output/receipt.png
```

The generator returns a clean, unrotated receipt by default. One `NoiseConfig`
controls scanner noise, wrinkles, and receipt rotation:

```sh
uv run receiptgen --layout retail --seed 24 --noise \
  --json -o output/receipt.png
```

Images are PNG by default; use the output filename extension to choose another
supported image format. `--json` writes the matching metadata beside the image.

## Python

```python
from receiptgen import (
    CameraConfig,
    CameraNoiseConfig,
    LayoutConfig,
    NoiseConfig,
    ReceiptConfig,
    RotationConfig,
    WrinkleConfig,
    generate_receipt,
)

config = ReceiptConfig(
    layout=LayoutConfig.retail(),
    noise=NoiseConfig(enabled=False),
    camera=CameraConfig(enabled=False),
)
receipt = generate_receipt(config, seed=24)
receipt.image  # a Pillow image; display it in a notebook or save it yourself
receipt.data  # matching structured receipt data
```

`NoiseConfig` contains nested `RotationConfig` and `WrinkleConfig` settings.
Its parent switch is off by default, so the basic SDK path is clean. Camera
framing and camera-level noise are grouped in `CameraConfig`; its nested
`CameraNoiseConfig` is off by default, even when camera treatment is enabled.

Set `CameraConfig(enabled=True)` to compose the approved tabletop. Add
`CameraNoiseConfig(enabled=True)` inside it to enable camera-level noise. The
catalog also lets users open a larger receipt preview by clicking its image.

## Layouts

ReceiptGen includes 22 mockup-based families: fast food, restaurant, settled
ticket, split seat, grocery VAT, café note, closed bill, café, tea bar, Comalito,
table service, paid restaurant check, retail, UK canteen, big box, kiosk,
produce, BBQ, fuel, pharmacy, warehouse, and the `infinite` meta-layout. The
layout registry is the source of truth; list layouts with
`uv run receiptgen --help` or browse them in the [layout catalog](website/README.md).
Tune every Augraphy noise setting for one receipt in the [HTML noise playground](website/public/noise-playground.html).

Each layout generates a complete receipt through the same API. Document effects
and camera effects use separate grouped configurations.

## Package structure

- `src/receiptgen/` holds the stable public API, configuration, registry, and
  generation pipeline.
- `src/receiptgen/layouts/` contains family-specific content and renderers.
- `src/receiptgen/rendering/` contains the shared canvas, barcode, noise,
  rotation, wrinkles, and optional background composition.
- `src/receiptgen/data/` contains catalogs, fonts, identifiers, profiles, and
  resource helpers. English runtime resources live under `resources/english/`.

## Examples

- [`notebooks/`](notebooks/) contains short SDK examples for Jupyter.
- [`docs/examples/layouts/`](docs/examples/layouts/) contains generated receipt images and
  matching metadata.
- [`assets/imitations/`](assets/imitations/) contains visual references and
  comparison material for selected layouts.
- [`agents/`](agents/) contains the project workflow and layout guidance for
  contributors and coding agents.

## Development

```sh
uv sync --group dev
uv run pytest
uv run ruff check .
uv run ruff format --check .
```
