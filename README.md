# ReceiptGen

**Randomized Israeli and US thermal receipts for OCR, document AI, and
synthetic data.** Every receipt is a realistic image plus a validated JSON
record.

<table>
  <tr>
    <td align="center"><img src="docs/examples/legacy.png" width="210" alt="Legacy receipt"></td>
    <td align="center"><img src="docs/examples/classic.png" width="210" alt="Classic receipt"></td>
    <td align="center"><img src="docs/examples/legacy-noisy.png" width="210" alt="Noisy legacy receipt"></td>
    <td align="center"><img src="docs/examples/thermal.jpg" width="210" alt="Thermal receipt photo"></td>
    <td align="center"><img src="docs/examples/fast-food.jpg" width="210" alt="Fast-food order receipt photo"></td>
  </tr>
  <tr>
    <td align="center"><strong>legacy</strong><br>large store heading, weighed rows</td>
    <td align="center"><strong>classic</strong><br>metadata block, compact table</td>
    <td align="center"><strong>scanner noise</strong><br>same receipt, degraded</td>
    <td align="center"><strong>thermal photo</strong><br>US grocery layout, camera pass</td>
    <td align="center"><strong>fast-food</strong><br>pickup number, combo modifiers, yellow edge print</td>
  </tr>
</table>

The Israeli examples use light noise and rotation so the text stays readable.
The US grocery and fast-food examples use the photo-realistic camera pass.
All four layouts are configurable from the CLI and Python API.

## Try it

```bash
uv sync
uv run receiptgen
open output/receipt-001.png

# Clean, classic 448x888 receipt
uv run receiptgen --layout classic --no-noise --no-rotation

# US grocery thermal receipt with a wooden tabletop
uv run receiptgen --layout thermal --background wood --seed 2

# Fast-food order receipt on a pale wood counter
uv run receiptgen --layout fast-food --seed 22 --json -o fast-food.jpg

# Reproducible batch with JSON sidecars
uv run receiptgen -n 10 --seed 7 -o batch/ --json
```

Without `-o`, images go to `output/`. A path with `.png`, `.jpg`, `.jpeg`, or
`.pdf` is treated as one file; anything else is a directory of numbered files.

## Receipt styles

| | `legacy` | `classic` | `thermal` | `fast-food` |
| --- | --- | --- | --- | --- |
| Market | Israeli supermarket | Israeli supermarket | US grocery | US quick service |
| Header | Date first, then a large store name | Store name first | Centered store name | Logo, order stickers, large pickup number |
| Details | Phone, fax, address, email | Phone, fax, address, email, domain | Address, phone | Address, phone, store, kiosk, timestamp |
| Items | Weighed produce and unit-priced goods | Compact weighed-goods table | Name left, price right, multiplier below | Quantity, item, price, indented combo modifiers |
| Footer | Barcode, receipt number, checkout | Barcode | Payment, thank-you, barcode | Take-out total, payment, sale ID |
| Paper | White scan | White scan | Warm thermal paper on a tabletop | Long roll, yellow edge printing, mirrored text and QR show-through |
| Default | Random choice | Random choice | Opt-in only | Opt-in only |

By default ReceiptGen randomly picks one of the two Israeli templates, then
samples the page width, height, text size, font, item count, spacing, page tilt,
and optional scanner noise. The English presets are opt-in so
existing seeds and datasets keep producing the same output. A seed always
reproduces the same image, layout, and data.

## What the JSON looks like

Each image can have a matching `.json` sidecar. This is an excerpt from
[`legacy.json`](docs/examples/legacy.json); the full file is linked below.
Sidecars written by the current version also include `photo`, `time`, and
`payment_method` fields.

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
Newer sidecars also include a `photo` flag that records whether the camera pass
ran. Other examples:

- [`classic.png`](docs/examples/classic.png) · [`classic.json`](docs/examples/classic.json)
- [`legacy-noisy.png`](docs/examples/legacy-noisy.png) · [`legacy-noisy.json`](docs/examples/legacy-noisy.json)
- [`thermal.jpg`](docs/examples/thermal.jpg) · [`thermal.json`](docs/examples/thermal.json)
- [`fast-food.jpg`](docs/examples/fast-food.jpg) · [`fast-food.json`](docs/examples/fast-food.json)

Fast-food metadata includes an `order_number` for pickup and a separate
`receipt_id` for the sale. A combo item's `total` is the price printed on its
main row. Modifier rows inherit the parent quantity. Each modifier has its own
`total`, with `null` for an included option whose price cell is blank. The
subtotal includes both base item totals and priced modifiers.

An excerpt of the thermal sidecar shows the English/US fields, the 8.25% tax
rate, the `photo` flag, and the payment method:

```json
{
  "seed": 2,
  "noisy": false,
  "rotated": false,
  "photo": true,
  "layout": { "preset": "thermal", "width": 415, "height": 778 },
  "store": "Maple Mart",
  "date": "03/14/2025",
  "time": "17:25",
  "payment_method": "CASH",
  "vat_rate": 0.0825,
  "subtotal": 120.38,
  "vat": 9.93,
  "total": 130.31
}
```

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

For a photo of a US grocery receipt:

```python
from receiptgen import LayoutConfig, PhotoConfig, ReceiptConfig, ReceiptGenerator

config = ReceiptConfig(
    layout=LayoutConfig.thermal(),
    language="english",
    faker_locale="en_US",
    direction="ltr",
    max_product_name_length=26,
    min_items=4,
    max_items=12,
    vat_rate=0.0825,
    photo=PhotoConfig(background="wood"),
)
receipt = ReceiptGenerator(config, seed=2).generate()

receipt.image.save("thermal.jpg", quality=90)
receipt.save_metadata("thermal.jpg")
print(receipt.photo, receipt.image.mode, receipt.data.total)
```

The camera pass is enabled automatically for `LayoutConfig.thermal()` when
`photo` is omitted. Pass `PhotoConfig(enabled=False)` for a flat receipt.

## Extract data with Pydantic AI

Generated receipts are designed to be used as OCR and vision-model inputs. A
complete walkthrough is in
[`docs/pydantic-ai-extraction.md`](docs/pydantic-ai-extraction.md): it sends
[`daily-basket.png`](docs/examples/daily-basket.png) to a Pydantic AI agent and
returns typed JSON with the merchant, line items, tax, and totals.

```bash
uv run --with pydantic-ai --with python-dotenv \
  python examples/pydantic_ai_extract.py docs/examples/daily-basket.png
```

The runnable script is
[`examples/pydantic_ai_extract.py`](examples/pydantic_ai_extract.py); the
recorded result is
[`daily-basket.json`](docs/examples/daily-basket.json). It is a useful smoke
test because the extracted rows, tax, and total can be checked against each
other.

The same schema can extract a photographed fast-food receipt. This example
shows the input image and the JSON returned by the model:

![Pine Street Burgers receipt photo](docs/examples/pine-street-burgers.png)

See the complete extraction in
[`pine-street-burgers.json`](docs/examples/pine-street-burgers.json).

```json
{
  "title": "Pine Street Burgers",
  "address": "65918 Wallace Center Apt. 533, South Jason, MN 64454",
  "store_num": 98,
  "items": [
    {"name": "Side Salad", "amount": 1.0, "price_per_unit": 3.56, "unit_of_mesaurement": "each", "total_price": 3.56},
    {"name": "Lemon Iced Tea", "amount": 2.0, "price_per_unit": 6.11, "unit_of_mesaurement": "each", "total_price": 12.22},
    {"name": "Cheddar Bites", "amount": 1.0, "price_per_unit": 2.36, "unit_of_mesaurement": "each", "total_price": 2.36},
    {"name": "Vanilla Shake", "amount": 1.0, "price_per_unit": 6.65, "unit_of_mesaurement": "each", "total_price": 6.65},
    {"name": "Classic Burger", "amount": 1.0, "price_per_unit": 4.13, "unit_of_mesaurement": "each", "total_price": 4.13},
    {"name": "Chicken Sandwich Combo", "amount": 1.0, "price_per_unit": 8.06, "unit_of_mesaurement": "each", "total_price": 8.06},
    {"name": "Regular Fries", "amount": 1.0, "price_per_unit": 0.0, "unit_of_mesaurement": "each", "total_price": 0.0},
    {"name": "Lg Lemonade", "amount": 1.0, "price_per_unit": 0.5, "unit_of_mesaurement": "each", "total_price": 0.5},
    {"name": "Honey Mustard", "amount": 1.0, "price_per_unit": 0.0, "unit_of_mesaurement": "each", "total_price": 0.0},
    {"name": "Soft Serve Cup", "amount": 1.0, "price_per_unit": 2.74, "unit_of_mesaurement": "each", "total_price": 2.74},
    {"name": "Double Burger Combo", "amount": 3.0, "price_per_unit": 12.97, "unit_of_mesaurement": "each", "total_price": 38.91},
    {"name": "Onion Rings", "amount": 3.0, "price_per_unit": 0.0, "unit_of_mesaurement": "each", "total_price": 0.0},
    {"name": "Lemonade", "amount": 3.0, "price_per_unit": 6.48, "unit_of_mesaurement": "each", "total_price": 19.44},
    {"name": "Cheddar Bites", "amount": 3.0, "price_per_unit": 1.66, "unit_of_mesaurement": "each", "total_price": 4.99},
    {"name": "Soft Serve Cup", "amount": 1.0, "price_per_unit": 0.0, "unit_of_mesaurement": "each", "total_price": 0.0}
  ],
  "total_before_tax": 103.56,
  "tax_info": {"rate": 8.25, "of_type": "%"},
  "total_final": 112.1,
  "has_greeting": true
}
```

## Layouts

```python
from receiptgen import IntRange, LayoutConfig, LayoutPreset, ReceiptConfig

layout = LayoutConfig(
    preset=LayoutPreset.LEGACY,
    width=IntRange(minimum=360, maximum=420),
    height=IntRange(minimum=850, maximum=1000),
    text_size_divisor=IntRange(minimum=30, maximum=34),
    shuffle_probability=0.0,  # opt-in section reordering
    include_probability=1.0,  # opt-in section omission
)
config = ReceiptConfig(layout=layout)
```

- `LayoutConfig()` — random Israeli template and randomized geometry (default).
- `LayoutConfig.classic()` — fixed 448x888 classic receipt.
- `LayoutConfig.legacy()` — dataset-style template only.
- `LayoutConfig.thermal()` — English/US grocery thermal template.
- `LayoutConfig.fast_food()` — US quick-service receipt. Pass it to
  `ReceiptConfig(layout=LayoutConfig.fast_food())` for the bundled menu and camera defaults.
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

## Photo-realistic camera pass

The `thermal` preset turns a flat render into a phone photo: warm paper, faded
thermal ink, a cylindrical bend, corner curl, a procedural tabletop, contact and
cast shadows, uneven lighting, grain, and JPEG compression.

```python
from receiptgen import LayoutConfig, PhotoConfig, ReceiptConfig

config = ReceiptConfig(
    layout=LayoutConfig.thermal(),
    language="english",
    faker_locale="en_US",
    direction="ltr",
    photo=PhotoConfig(
        background="wood",  # auto, wood, light-wood, fabric, desk, tile, or paper
        scale=1.45,
        bend=0.65,
        shadow=0.62,
        lighting=0.26,
        fade=0.24,
        grain=1.8,
        blur=0.55,
        jpeg_quality=86,
    ),
)
```

The camera pass is deterministic for a seed and runs by default for
`thermal` and `fast-food`. Fast-food photos use the supplied 1060 × 1484 wood photograph at native resolution.
Scanner noise applies to the receipt by default. Use `NoiseConfig(scope="image")`
or `--noise-scope image` to include the tabletop, or `--no-noise` to disable it.
Photo mode supplies its own rotation.

The other surfaces and props are generated from seeded fractal noise, so the package
stays small and every background is reproducible. Scanner noise still uses
Augraphy; the bend, lighting, and shadow model is implemented directly with
Pillow and NumPy, inspired by SynthDoG and open receipt-photo pipelines.

### Fast-food variation

Omit `--seed` for a fresh fictional order in the fast-food layout. The default
uses Share Tech Mono, the bundled light-wood tabletop, red order-seal stickers,
yellow edge print, and 7–10 line items. The pickup number and indented combo
modifier rows are part of the layout.

```sh
uv run receiptgen --layout fast-food --seed 22 --background auto --json -o variant.jpg
uv run receiptgen --layout fast-food --seed 22 --items 3 --no-photo -o short.png
```

In Python, set `ReceiptConfig.fast_food` to a `FastFoodConfig` with optional
`font`, `stickers`, and `edge_print` settings. Use `PhotoConfig(background=...)`
for the tabletop and set `min_items` and `max_items` to the same value for an
exact item count. Use `"auto"` to sample a feature deterministically by receipt
seed. Appearance controls preserve structured order data.

## CLI reference

| Option | Default | Purpose |
| --- | --- | --- |
| `-o, --out` | `output/` | File or batch directory |
| `-n, --count` | `1` | Number of receipts |
| `--seed` | random | Reproduce a batch exactly |
| `--layout` | `random` | `random`, `classic`, `legacy`, `thermal`, or `fast-food` |
| `--width` | sampled | Exact image width |
| `--shuffle-sections` | `0.0` | Chance of reordering sections |
| `--noise / --no-noise` | enabled | Scanner noise |
| `--noise-probability` | `0.4` | Strength of four ink effects |
| `--rotation / --no-rotation` | enabled | 2D and 3D rotation |
| `--max-angle` | `1.5` | Maximum in-plane degrees |
| `--perspective-probability` | `0.35` | Chance of a 3D tilt |
| `--photo / --no-photo` | auto | Camera pass, enabled for `thermal` and `fast-food` |
| `--background` | preset | `auto` for seeded selection, or `wood`, `light-wood`, `fabric`, `desk`, `tile`, or `paper` |
| `--items` | preset | Fixed count `N` or inclusive seeded range `MIN-MAX` |
| `--fast-food-font` | `share-tech-mono` | `share-tech-mono`, `courier`, or `auto` |
| `--stickers` | `on` | Fast-food stickers, `on`, `off`, or `auto` |
| `--edge-print` | `on` | Fast-food edge legend, `on`, `off`, or `auto` |
| `--json` | off | Write metadata sidecars |
| `--format` | inferred | `png`, `jpeg`, or `pdf` |
| `-q, --quiet` | off | Hide per-file summaries |

## Dataset and layout workflow

The thermal and fast-food layouts were designed from
[`docjay131/receipts-ocr-dataset`](https://huggingface.co/datasets/docjay131/receipts-ocr-dataset),
230 English/US receipt photos with Gemini-extracted JSON labels (MIT). The
dataset is not bundled; it is downloaded on demand and cached outside the repo.
The fast-food preset uses row 20 of the training split as its reference for
the pickup number, combo rows, stickers, and reverse-side print.

The workflow for adding another family is documented for agents:

- [`agents/AGENTS.md`](agents/AGENTS.md) — dataset access, schema, inspection
  commands, layout taxonomy, implementation map, and guardrails.
- [`agents/skills/receipt-layouts/SKILL.md`](agents/skills/receipt-layouts/SKILL.md)
  — look, measure, implement, render, compare, test, and document a new layout,
  using the thermal preset as the worked example.

## Development

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

Tests cover layouts, rendering, rotation, noise, photo backgrounds, the camera
pass, metadata, catalogs, CLI, determinism, and file formats.
