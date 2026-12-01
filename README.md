# Receipt extraction example

A vision model extracts structured data from a photographed fast-food receipt.

<p align="center">
  <img src="docs/examples/pine-street-burgers.png" width="240" alt="Pine Street Burgers receipt photo">
  <img src="docs/examples/copper-griddle.png" width="240" alt="Copper Griddle receipt photo">
</p>

## Extracted JSON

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

The [JSON file](docs/examples/pine-street-burgers.json) and
[receipt image](docs/examples/pine-street-burgers.png) are available separately.

## Coherent semantic receipts (opt-in)

Legacy generation samples product names and prices independently, so a repeated
product can print at two different prices. Pass `--semantic` to generate from a
bundled merchant profile instead: one store identity, one menu price per product,
explicit combo components and paid upgrades, and integer-cent arithmetic that is
validated before drawing.

```sh
uv run receiptgen --layout fast-food --semantic --profile copper-griddle \
  --seed 22 --json --no-photo --no-noise --no-rotation -o output/coherent.png
```

```python
from receiptgen.config import LayoutConfig, ReceiptConfig, SemanticConfig
from receiptgen.generator import generate_receipt

config = ReceiptConfig(
    layout=LayoutConfig.fast_food(),
    semantic=SemanticConfig(enabled=True, profile_id="copper-griddle"),
)
receipt = generate_receipt(config, seed=22)
```

Profiles live in `resources/<family>/profiles.json`. Omit `--profile` to let the
seed choose one from that layout family. The validator checks row arithmetic,
subtotal, tax, total, payment, repeated-product prices, and that the printed
identity comes from the selected profile. The image and JSON sidecar are both
built from that one validated transaction.

Semantic mode is opt-in for the original presets. Existing seeds, layouts,
and imitation replay recipes render byte-for-byte as before. The validator
represents discounts, and generated receipts use one printed price for repeated
products.

## Use the enriched name catalogs

For more product and merchant variety, load a supplemental catalog and pass it
to the generator. This opt-in keeps the original name pools available for seed
replay.

```python
from receiptgen import Catalog, LayoutConfig, ReceiptConfig, ReceiptGenerator

config = ReceiptConfig(layout=LayoutConfig.fast_food_hebrew())
catalog = Catalog.load(
    "hebrew/fast_food",
    max_product_name_length=config.max_product_name_length,
    enriched=True,
)
receipt = ReceiptGenerator(config, catalog=catalog).generate(seed=22)
```

Use `hebrew` or `english` for grocery names, `hebrew/fast_food` or
`english/fast_food` for fast food, and `english/restaurant` for restaurant
checks. Semantic and produce receipts draw their menus from merchant profiles.

## Generate a retail receipt

`retail` is an opt-in general merchandise receipt with a compact register
line, SKU and price columns, a settled card payment, and a transaction barcode.
It defaults to English. Select Hebrew for a mirrored right-to-left layout and
shekel amounts. The default photo closely frames the creased paper and uses a soft
Augraphy lighting gradient. Use `--no-photo --no-noise --no-rotation` for flat print.

```sh
uv run --locked receiptgen --layout retail --language english --seed 24 --items 3 \
  --no-noise --no-rotation --json -o retail-english.jpg
uv run --locked receiptgen --layout retail --language hebrew --seed 24 --items 3 \
  --no-noise --no-rotation --json -o retail-hebrew.jpg
```

- English [flat print](docs/examples/retail/retail-english-flat.png), [matching JSON](docs/examples/retail/retail-english-flat.json), and [photo](docs/examples/retail/retail-english.jpg)
- Hebrew [flat print](docs/examples/retail/retail-hebrew-flat.png), [matching JSON](docs/examples/retail/retail-hebrew-flat.json), and [photo](docs/examples/retail/retail-hebrew.jpg)

In Python, use `ReceiptConfig(layout=LayoutConfig.retail(), language="hebrew")`
with `ReceiptGenerator`. Pass a `FontBook` to override the preset's bundled font.

## Generate a produce receipt

`produce` is an opt-in English grocery preset with fruit and vegetables sold
by the pound and by the piece. It uses a fictional merchant profile and the
validated transaction builder by default. Weighed rows show pounds and price
per pound. The receipt closes with cash tender, change, and the number of
items scanned.

```sh
uv run --locked receiptgen --layout produce --seed 22 --json \
  --photo --no-noise --no-rotation -o output/produce-photo.jpg
```

[Photo example](docs/examples/produce-photo.jpg) · [Matching JSON](docs/examples/produce-photo.json) · [Flat receipt](docs/examples/produce.png) · [Reference comparison](docs/examples/produce-comparison.jpg)

Use `--items` to set a line count or inclusive range, `--profile` to select one
of the three fictional markets, and `--photo` for a camera render. In Python,
select `ReceiptConfig(layout=LayoutConfig.produce())`.

## Generate receipts in auto mode

The [Python SDK example](examples/receiptgen_auto.py) samples one of five
layouts, an item count, and a photo, scan, or flat capture mode for each
receipt. It saves a JPEG, receipt JSON, and sampled settings. Omit the seed
for a fresh batch.

```sh
uv run python examples/receiptgen_auto.py --seed 22 --count 10 --out output/auto
```

Use `--family restaurant --capture photo` to keep the restaurant layout and
monospaced thermal-printer font while varying orders and camera settings. Photo
mode uses the bundled light-wood tabletop from the fast-food preset. The
`codex/backgrounds` branch has the procedural tabletop options. The
[fast-food](assets/imitations/fast-food/) and
[restaurant](assets/imitations/restaurant/) imitation bundles include the
original references, approved renders, and exact replay recipes.

## Vary a fast-food receipt

```sh
uv run receiptgen --layout fast-food --seed 19 --count 8 --json \
  --vary-fast-food background angle shadow bend length edge reverse columns pickup-spacing \
  --out output/varied
```

Pass any subset of the component names after `--vary-fast-food`. Background
variation reframes the bundled light-wood tabletop. Angle variation stays
within 2.5° most of the time, with occasional angles up to 11°. Shadows vary
in direction, strength, and softness. The middle bend can land nearly anywhere
on the paper and range from almost flat to pronounced. Length fits the paper
to the order and defaults to 2–14 items. Item and price columns shift by a few
pixels, and the gap above the pickup number varies slightly. Use `--items` to
specify a count or range. Edge legends can appear on neither edge, either edge,
or both. Reverse print varies the mirrored copy, layout, placement, and faint
show-through. The current fast-food font candidate pool samples equally from
Share Tech Mono, Till Check Mono, Till Mono, and IBM Plex Mono; the matched
font crops are pending user approval. Use `--fast-food-font` to choose one
font explicitly. All listed variations are on by default for fast-food; pass
`--vary-fast-food` with a subset to choose components, or
`--no-fast-food-variation` to disable them. Edge and reverse variation also
work with `--no-photo`.

## Generate a Hebrew fast-food receipt

The Hebrew fast-food preset keeps the same paper geometry, pickup number, and
combo modifiers as the English fast-food receipt, but renders RTL Hebrew menu
content, shekel totals, and localized counter, sale, and payment labels.

```sh
uv run receiptgen --layout fast-food-hebrew --seed 22 --json \
  --out output/hebrew-fast-food
```

The preset uses the bundled Hebrew fast-food catalogues and samples from Heebo,
Heebo Medium, David Libre, Arial, and Gisha. Pass `--fast-food-font` to choose a
face explicitly; English fast-food faces are rejected for this preset. The same
`--vary-fast-food`, `--stickers`, `--edge-print`, and `--items` options apply.

[before and after examples](docs/examples/fast-food-hebrew/) use seed 22.
