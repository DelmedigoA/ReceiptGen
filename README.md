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

Semantic mode is off by default: existing seeds, layouts, and imitation replay
recipes render byte-for-byte as before. Discounts are represented in the
transaction validator but are never generated, because the current layouts have
no discount row; repeated products therefore always share one printed price.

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
