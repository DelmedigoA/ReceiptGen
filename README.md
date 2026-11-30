# ReceiptGen

**Randomized Israeli supermarket receipts for OCR, document AI, and synthetic
data.** Every receipt is a realistic image plus a validated JSON record.

<table>
  <tr>
    <td align="center"><img src="docs/examples/legacy.png" width="230" alt="Legacy receipt"></td>
    <td align="center"><img src="docs/examples/classic.png" width="230" alt="Classic receipt"></td>
    <td align="center"><img src="docs/examples/legacy-noisy.png" width="230" alt="Noisy legacy receipt"></td>
  </tr>
  <tr>
    <td align="center"><strong>legacy</strong><br>large store heading, weighed rows</td>
    <td align="center"><strong>classic</strong><br>metadata block, compact table</td>
    <td align="center"><strong>scanner noise</strong><br>same receipt, degraded</td>
  </tr>
</table>

The examples use light noise and rotation so the text stays readable. The
defaults are configurable from both the CLI and the Python API.

## Try it

```bash
uv sync
uv run receiptgen
open output/receipt-001.png

# Clean, classic 448x888 receipt
uv run receiptgen --layout classic --no-noise --no-rotation

# Reproducible batch with JSON sidecars
uv run receiptgen -n 10 --seed 7 -o batch/ --json
```

Without `-o`, images go to `output/`. A path with `.png`, `.jpg`, `.jpeg`, or
`.pdf` is treated as one file; anything else is a directory of numbered files.

## The two receipt styles

| | `legacy` | `classic` |
| --- | --- | --- |
| Header | Date first, then a large store name | Store name first |
| Details | Phone, fax, address, email | Phone, fax, address, email, domain |
| Items | Weighed produce and unit-priced goods | Compact weighed-goods table |
| Footer | Barcode, receipt number, checkout | Barcode |

By default ReceiptGen randomly picks one of the two templates, then samples the
page width, height, text size, font, item count, spacing, page tilt, and optional
scanner noise. A seed always reproduces the same image, layout, and data.

## What the JSON looks like

Each image can have a matching `.json` sidecar. This is an excerpt of the exact
output for [`legacy.png`](docs/examples/legacy.png); the full file is
[`legacy.json`](docs/examples/legacy.json).

```json
{
  "seed": 23,
  "noisy": false,
  "rotated": true,
  "image": "legacy.png",
  "layout": {
    "preset": "legacy",
    "width": 399,
    "height": 874,
    "text_size": 13,
    "sections": ["date", "store", "details", "separator", "items",
                 "summary", "barcode", "receipt_id", "checkout"]
  },
  "store": "בסט בייט",
  "date": "4-1-2024",
  "receipt_id": "11844",
  "checkout": "19",
  "phone": "08-7361668",
  "fax": "04-4221177",
  "address": "בן צבי יצחק 14, מסד, 0481559",
  "email": "shyrybn-symvn@lyhv.com",
  "items": [
    {
      "code": "7123284084438",
      "name": "שמיר מהדרין",
      "quantity": 0.493,
      "unit_price": 32.76,
      "total": 16.15,
      "weighed": true,
      "weighed_price": 32.76
    },
    {
      "code": "7506257191935",
      "name": "נענה כשר יבולי הכפר",
      "quantity": 2.0,
      "unit_price": 11.16,
      "total": 22.32,
      "weighed": false,
      "weighed_price": null
    }
  ],
  "subtotal": 236.18,
  "vat_rate": 0.18,
  "vat": 42.51,
  "total": 278.69,
  "barcode": "2283076577854324"
}
```

The example above is shortened to two items; the sidecar contains all eight.
Other examples:

- [`classic.png`](docs/examples/classic.png) · [`classic.json`](docs/examples/classic.json)
- [`legacy-noisy.png`](docs/examples/legacy-noisy.png) · [`legacy-noisy.json`](docs/examples/legacy-noisy.json)

## Python API

```python
from receiptgen import LayoutConfig, ReceiptConfig, ReceiptGenerator

config = ReceiptConfig(layout=LayoutConfig.legacy())
receipt = ReceiptGenerator(config, seed=23).generate()

receipt.save("receipt.png")
receipt.save_metadata("receipt.png")  # writes receipt.json

print(receipt.layout.width, receipt.data.total, len(receipt.data.items))
```

`receipt.data` is a Pydantic model. `receipt.image` is a Pillow image.
`receipt.layout` records the pre-rotation geometry and section order, so a
dataset can be filtered or reproduced later. Rotation adds white scan margins,
so the final image can be slightly larger than `layout.width × layout.height`.

## Layouts

```python
from receiptgen import IntRange, LayoutConfig, LayoutPreset, ReceiptConfig

layout = LayoutConfig(
    preset=LayoutPreset.LEGACY,
    width=IntRange(360, 420),
    height=IntRange(850, 1000),
    text_size_divisor=IntRange(30, 34),
    shuffle_probability=0.0,  # opt-in section reordering
    include_probability=1.0,  # opt-in section omission
)
config = ReceiptConfig(layout=layout)
```

- `LayoutConfig()` — random template and randomized geometry (default).
- `LayoutConfig.classic()` — fixed 448x888 classic receipt.
- `LayoutConfig.legacy()` — dataset-style template only.
- `ReceiptConfig(width=..., height=..., text_size=...)` — exact overrides.

Reuse one layout for a batch:

```python
generator = ReceiptGenerator(config, seed=1)
layout = generator.sample_layout(seed=0)

for index in range(10):
    receipt = generator.generate(seed=index, layout=layout)
```

## Noise and rotation

- **Noise:** Augraphy texture, scribbles, noisy lines, dirty drum, and
  letterpress. Enabled by default; `NoiseConfig(enabled=False)` disables it.
- **2D rotation:** subtle random angle, default ±1.5°.
- **3D rotation:** occasional perspective tilt, default 35% of receipts.

```python
from receiptgen import NoiseConfig, ReceiptConfig, RotationConfig

config = ReceiptConfig(
    noise=NoiseConfig(
        enabled=True,
        probability=0.15,
        letterpress_probability=0.2,
    ),
    rotation=RotationConfig(
        enabled=True,
        max_angle=1.2,
        perspective_probability=1.0,
        max_perspective=0.02,
    ),
)
```

CLI equivalents:

```bash
receiptgen --noise-probability 0.15 --max-angle 1.2 --perspective-probability 1.0
receiptgen --no-rotation
receiptgen --no-noise
```

## CLI reference

| Option | Default | Purpose |
| --- | --- | --- |
| `-o, --out` | `output/` | File or batch directory |
| `-n, --count` | `1` | Number of receipts |
| `--seed` | random | Reproduce a batch exactly |
| `--layout` | `random` | `random`, `classic`, or `legacy` |
| `--width` | sampled | Exact image width |
| `--shuffle-sections` | `0.0` | Chance of reordering sections |
| `--noise / --no-noise` | enabled | Scanner noise |
| `--noise-probability` | `0.4` | Strength of four ink effects |
| `--rotation / --no-rotation` | enabled | 2D and 3D rotation |
| `--max-angle` | `1.5` | Maximum in-plane degrees |
| `--perspective-probability` | `0.35` | Chance of a 3D tilt |
| `--json` | off | Write metadata sidecars |
| `--format` | inferred | `png`, `jpeg`, or `pdf` |
| `-q, --quiet` | off | Hide per-file summaries |

## Development

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

Tests cover layouts, rendering, rotation, noise, metadata, catalogs, CLI,
determinism, and file formats.
