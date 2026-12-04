# Receipt extraction example

## Generate a café receipt

The opt-in `cafe` layout renders a dense POS check with quantity, rate, and
amount columns, 9% GST, five-cent cash rounding, payment, and tender lines.
English is the default. Select `--language hebrew` for the Hebrew RTL menu.

```sh
uv run receiptgen --layout cafe --seed 22 --json -o output/cafe.png
uv run receiptgen --layout cafe --language hebrew --seed 22 --json \\
  -o output/cafe-hebrew.png
```

<p align="center">
  <img src="docs/examples/cafe/english.png" width="280" alt="English café receipt example">
  <img src="docs/examples/cafe/hebrew.png" width="280" alt="Hebrew café receipt example">
</p>

A vision model extracts structured data from a photographed fast-food receipt.

<p align="center">
  <img src="docs/examples/pine-street-burgers.png" width="240" alt="Pine Street Burgers receipt photo">
  <img src="docs/examples/copper-griddle.png" width="240" alt="Copper Griddle receipt photo">
</p>

## Generate the Comalito dine-in receipt

`comalito` is an opt-in Singapore restaurant receipt with a centered original
mark, order status and guest count, itemized quesadillas, service charge, GST,
and total payable. The English layout uses the Till Check Mono font. Use
`--no-noise --no-rotation` for a clean flat print.

```sh
uv run --locked receiptgen --layout comalito --seed 22 --items 2 --no-noise --no-rotation --json -o comalito.png
```

The retained [reference and approved comparison](assets/imitations/comalito/)
preserve the visual study. [Generated example](docs/examples/comalito/english.png)
and [matching metadata](docs/examples/comalito/english.json).

## Generate the tea-bar queue ticket

`tea-bar` is an opt-in Singapore tea-bar ticket with an original centered leaf
roundel, a prominent queue number, a two-column POS metadata grid, drink
modifiers, a 5% or 10% transaction discount, GST, and a card or cash payment.
English prints 9% Singapore GST; `--language hebrew` prints an RTL Israeli
variant with 18% VAT. Both are flat prints, and the queue number is independent
of the receipt number.

```sh
uv run --locked receiptgen --layout tea-bar --language english --seed 22 \
  --items 1 --no-photo --no-noise --no-rotation --json -o english.png
uv run --locked receiptgen --layout tea-bar --language hebrew --seed 22 \
  --items 1 --no-photo --no-noise --no-rotation --json -o hebrew.png
```

The [reference, approved mockup, and 16-seed variation sheet](assets/imitations/tea-bar/)
preserve the visual study. [English example](docs/examples/tea-bar/english.png)
· [JSON](docs/examples/tea-bar/english.json) ·
[Hebrew example](docs/examples/tea-bar/hebrew.png) ·
[JSON](docs/examples/tea-bar/hebrew.json).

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
checks. Paid restaurant checks use `english/restaurant_check` or
`hebrew/restaurant_check`. Semantic and produce receipts draw their menus from
merchant profiles.

## Capture defaults

Most presets render flat by default. English and Hebrew fast-food use the
camera pass by default. The settled ticket and closed bill can also use it via
`--photo` or `PhotoConfig(enabled=True)`. All camera receipts use the bundled
light-wood tabletop. Paid restaurant checks render clean, without scanner noise,
by default.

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
  -o output/produce.png
```

[Flat receipt](docs/examples/produce.png) · [Matching JSON](docs/examples/produce.json) · [Reference comparison](docs/examples/produce-comparison.jpg)

Use `--items` to set a line count or inclusive range and `--profile` to select
one of the three fictional markets. Produce is always flat; the camera pass is
only available for the fast-food layouts. In Python, select
`ReceiptConfig(layout=LayoutConfig.produce())`.

## Generate a paid restaurant check

`restaurant-check` and `restaurant-check-hebrew` are opt-in paid table-service
presets. They print the card authorization, a selected 20% tip, and the final
tip-inclusive amount. The selected tip is based on subtotal and rounded to
cents. The printed card authorization remains the pre-tip total. Both variants
use US dollars and an 8.875% tax rate; the Hebrew variant translates the labels
and mirrors the columns for RTL reading. Scanner noise is off by default, with
no scene or tabletop background.

```sh
uv run --locked receiptgen --layout restaurant-check --seed 104 --items 6 \
  --no-rotation --json -o output/restaurant-check.png
uv run --locked receiptgen --layout restaurant-check-hebrew --seed 104 --items 6 \
  --no-rotation --json -o output/restaurant-check-hebrew.png
```

See the [English and Hebrew examples](docs/examples/restaurant-check/README.md)
and the [reference comparison and replay bundle](assets/imitations/restaurant-check/README.md).

## Generate infinite layouts

`infinite` combines compatible headers, item rows, totals, and other sections
from existing designs. It samples the section order and optional blocks while
keeping the required fields for the sale. Batches mix English and Hebrew.
Retail and fast food are available in both languages. Produce and restaurant
checks are available in English. The preset uses each transaction's bundled
merchant data and applies scanner noise and rotation by default.

```sh
uv run --locked receiptgen --layout infinite --seed 0 --count 12 --json \
  -o output/infinite
uv run --locked receiptgen --layout infinite --language hebrew --seed 22 --json \
  -o output/infinite-hebrew.png
```

Use the same seed and settings to replay the whole receipt. To keep a design
and generate different orders, sample the design once and pass it to
`generate`. The design carries its language, transaction type, section order,
typeface, and block styles. Paper length grows to fit the new order.

```python
from receiptgen import LayoutConfig, ReceiptConfig, ReceiptGenerator

generator = ReceiptGenerator(ReceiptConfig(layout=LayoutConfig.infinite()))
design = generator.sample_layout(seed=10)
first = generator.generate(seed=40, layout=design)
second = generator.generate(seed=41, layout=design)
```

The JSON sidecar saves the concrete design and the generation settings. Pass
its `layout` object to `InfiniteLayout.model_validate()` and its `settings`
object to `ReceiptConfig.model_validate()` to restore them. If you supplied
your own font palette, use the same fonts when replaying. To pin the language
in Python, pass `language="hebrew"` or `language="english"` to
`LayoutConfig.infinite()`.

See the [sample batch and matching JSON](docs/examples/infinite/README.md).

## Generate a UK canteen receipt

The opt-in `canteen-uk` layout prints a paid GBP receipt. The item table shows
quantity, name, VAT-inclusive unit price, and line total. The summary splits
the gross total into its net subtotal and VAT, followed by the card payment,
masked card suffix, and till details. Merchants and transaction data are
fictional. Hebrew mirrors the table and keeps GBP and the UK checkout rules.

```sh
uv run --locked receiptgen --layout canteen-uk --seed 22 --items 5 --json \
  --no-photo --no-noise --no-rotation -o output/canteen-uk.png
uv run --locked receiptgen --layout canteen-uk-hebrew --seed 22 --items 5 --json \
  --no-photo --no-noise --no-rotation -o output/canteen-uk-hebrew.png
uv run --locked receiptgen --layout canteen-uk --seed 22 --items 5 --json \
  --photo --no-noise --no-rotation -o output/canteen-uk-photo.jpg
```

| Example | Receipt | Matching JSON |
| --- | --- | --- |
| English print | [PNG](docs/examples/canteen-uk.png) | [JSON](docs/examples/canteen-uk.json) |
| Hebrew print | [PNG](docs/examples/canteen-uk-hebrew.png) | [JSON](docs/examples/canteen-uk-hebrew.json) |
| English camera photo | [JPEG](docs/examples/canteen-uk-photo.jpg) | [JSON](docs/examples/canteen-uk-photo.json) |

In Python, select `ReceiptConfig(layout=LayoutConfig.canteen_uk())` and pass
`language="hebrew"` to render in Hebrew. Pass a `FontBook` to
`generate_receipt` to supply an explicit typeface.

## Generate a self-order kiosk ticket

`kiosk` is an opt-in self-order receipt with a framed queue number, kiosk
reference, quantity-prefixed menu rows, a tax-inclusive total, and a card
terminal authorization slip. Menu prices already include tax: the English
receipt prints 9% GST inside the grand total, and the Hebrew receipt prints
18% VAT inside the total. Both are rendered flat by default; pass `--photo`
for the camera pass. `kiosk-hebrew` mirrors the columns right-to-left and uses
the bundled Hebrew catalogue and fonts.

```sh
uv run --locked receiptgen --layout kiosk --seed 22 --items 4 --json \
  --no-photo --no-noise --no-rotation -o english.png
uv run --locked receiptgen --layout kiosk-hebrew --seed 22 --items 4 --json \
  --no-photo --no-noise --no-rotation -o hebrew.png
```

- English [flat receipt](docs/examples/kiosk/english.png) and [matching JSON](docs/examples/kiosk/english.json), plus a [photo](docs/examples/kiosk/english-photo.jpg)
- Hebrew [flat receipt](docs/examples/kiosk/hebrew.png) and [matching JSON](docs/examples/kiosk/hebrew.json)
- [Reference comparison](docs/examples/kiosk/comparison.jpg) against `cindyliang/receipts-v1` train row 16

In Python, use `ReceiptConfig(layout=LayoutConfig.kiosk())` or
`ReceiptConfig(layout=LayoutConfig.kiosk_hebrew())`.

## Generate receipts in auto mode

The [Python SDK example](examples/receiptgen_auto.py) samples one of five
layouts, an item count, and a scan or flat capture mode for each receipt by
default. It saves a JPEG, receipt JSON, and sampled settings. Omit the seed
for a fresh batch.

```sh
uv run python examples/receiptgen_auto.py --seed 22 --count 10 --out output/auto
```

Pass `--capture photo --family fast-food` to opt into the camera pass. Auto mode
requires that family to be selected explicitly for photo capture. Photo mode
uses the bundled light-wood tabletop from the fast-food preset.
The [fast-food](assets/imitations/fast-food/) and
[restaurant](assets/imitations/restaurant/) imitation bundles include the
original references, approved renders, and exact replay recipes.

## Vary a fast-food receipt

The fast-food presets are the only layouts that use the bundled light-wood
tabletop. Every other preset always renders flat.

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
show-through. The default fast-food sampler keeps its original font behavior so
existing seeds retain their output. Pass `--fast-food-font diverse` to opt into
the expanded curated pool; `auto` retains the original sampler. Or name a face
explicitly. All listed variations are on by default for fast-food; pass
`--vary-fast-food` with a subset to choose components, or
`--no-fast-food-variation` to disable them. Edge and reverse variation also
work with `--no-photo`.

## Generate a Hebrew fast-food receipt

The Hebrew fast-food preset keeps the same paper geometry, pickup number,
bundled light-wood tabletop, and combo modifiers as the English fast-food
receipt, but renders RTL Hebrew menu content, shekel totals, and localized
counter, sale, and payment labels.

```sh
uv run receiptgen --layout fast-food-hebrew --seed 22 --json \
  --out output/hebrew-fast-food
```

The preset uses the bundled Hebrew fast-food catalogues and samples from Heebo,
Heebo Medium, David Libre, Arial, and Gisha. Pass `--fast-food-font` to choose a
face explicitly; English fast-food faces and the English-only `diverse` sampler
are rejected for this preset. The same
`--vary-fast-food`, `--stickers`, `--edge-print`, and `--items` options apply.

[before and after examples](docs/examples/fast-food-hebrew/) use seed 22.

## Generate an English or Hebrew specialty receipt

The following presets are opt-in. Choose the print language with `--language`
or the `ReceiptConfig.language` field. Each example has a matching JSON sidecar.

| Preset | Printed structure | English | Hebrew |
| --- | --- | --- | --- |
| `settled-ticket` | Phone order with a prominent settled status, tender, change, ticket number, and two timestamps | [Image](docs/examples/settled-ticket/english.png) · [JSON](docs/examples/settled-ticket/english.json) | [Image](docs/examples/settled-ticket/hebrew.png) · [JSON](docs/examples/settled-ticket/hebrew.json) |
| `split-seat` | USD table check with long asterisk dividers, subtotals and tax by guest, and a combined balance | [Image](docs/examples/split-seat/english.png) · [JSON](docs/examples/split-seat/english.json) | [Image](docs/examples/split-seat/hebrew.png) · [JSON](docs/examples/split-seat/hebrew.json) |
| `grocery-vat` | ZAR checkout with pack sizes, a weighed row, and a separate VAT table | [Image](docs/examples/grocery-vat/english.png) · [JSON](docs/examples/grocery-vat/english.json) | [Image](docs/examples/grocery-vat/hebrew.png) · [JSON](docs/examples/grocery-vat/hebrew.json) |
| `cafe-note` | French café check with a slanted wordmark, euro total, and tax-inclusive prices | [Image](docs/examples/cafe-note/english.png) · [JSON](docs/examples/cafe-note/english.json) | [Image](docs/examples/cafe-note/hebrew.png) · [JSON](docs/examples/cafe-note/hebrew.json) |
| `closed-bill` | Crêperie check with whole-rupiah amounts, cash tender, change, and a closing timestamp | [Image](docs/examples/closed-bill/english.png) · [JSON](docs/examples/closed-bill/english.json) | [Image](docs/examples/closed-bill/hebrew.png) · [JSON](docs/examples/closed-bill/hebrew.json) |
| `table-service` | Flat restaurant check with a leaf mark, lunch discount, and savings line; English adds US sales tax, Hebrew includes VAT | [Image](docs/examples/table-service/english.png) · [JSON](docs/examples/table-service/english.json) | [Image](docs/examples/table-service/hebrew.png) · [JSON](docs/examples/table-service/hebrew.json) |
| `tea-bar` | Singapore queue ticket with an original leaf roundel, prominent queue number, discounted subtotal, GST, and card or cash payment | [Image](docs/examples/tea-bar/english.png) · [JSON](docs/examples/tea-bar/english.json) | [Image](docs/examples/tea-bar/hebrew.png) · [JSON](docs/examples/tea-bar/hebrew.json) |

```sh
uv run receiptgen --layout split-seat --language hebrew --seed 50 --items 5 \
  --no-photo --no-noise --no-rotation --json -o split-seat.png
uv run --locked receiptgen --layout table-service --language english --seed 22 \
  --no-photo --no-noise --no-rotation --json -o english-generated.png
uv run --locked receiptgen --layout table-service --language hebrew --seed 22 \
  --no-photo --no-noise --no-rotation --json -o hebrew.png
```

Use `--font PATH` to supply a body typeface. The fonts must support the selected
language. `table-service` defaults to Gisha Bold; use `--table-service-font PATH`
to override it. The [layout review notes](docs/receipts/README.md) provide each
example's seed, item count, reference, and variation details. The
[table-service reference and replay bundle](assets/imitations/table-service/)
preserves the original visual study.

## Generate a big-box gift-card receipt

The opt-in `big-box` preset prints a US cash sale and its gift-card activation
record for the fictional Market Ridge store. The Hebrew variant mirrors the
columns and localizes the store, merchandise, and payment text. Both render
USD amounts. The gift card is exempt from the sample sales tax, which applies
to merchandise only. Account numbers show a synthetic four-digit suffix.

```sh
uv run --locked receiptgen --layout big-box --seed 22 --json \
  --no-photo --no-noise --no-rotation -o output/big-box.png
uv run --locked receiptgen --layout big-box-hebrew --seed 22 --items 5 --json \
  --no-photo --no-noise --no-rotation -o output/big-box-hebrew.png
uv run --locked receiptgen --layout big-box --seed 22 --json \
  --photo --no-noise --no-rotation -o output/big-box-photo.jpg
```

| Example | Image | Metadata |
| --- | --- | --- |
| English gift card only | [PNG](docs/examples/big-box.png) | [JSON](docs/examples/big-box.json) |
| English photo of the same transaction | [JPEG](docs/examples/big-box-photo.jpg) | [JSON](docs/examples/big-box-photo.json) |
| Hebrew gift card and merchandise | [PNG](docs/examples/big-box-hebrew.png) | [JSON](docs/examples/big-box-hebrew.json) |

`--items` sets a line count or inclusive range including the gift card. Add
`--photo` for a camera render. In Python, use
`ReceiptConfig(layout=LayoutConfig.big_box())` and set `language="hebrew"`
for RTL print. Pass a single-font `FontBook` to the generator to override the
default typeface.
## Choose receipt fonts

Font controls are opt-in and belong to the layout they affect. Without a font
option, each preset keeps its existing typeface behavior and seeded output.
Use `auto` for deterministic sampling from fonts selected for that layout and
script, or pass a font name to pin it. English layouts accept `share-tech-mono`,
`till-check-mono`, `till-mono`, `ibm-plex-mono`, and `noto-sans-mono`. Font
names are checked against the receipt language and glyph coverage;
generation reports unsupported characters instead of silently drawing missing
glyph boxes.

```sh
uv run receiptgen --layout thermal --thermal-font auto --seed 42 -o thermal.png
```

The Python API uses the same layout-specific fields:

```python
from receiptgen import LayoutConfig, ReceiptConfig, ReceiptGenerator

config = ReceiptConfig(
    layout=LayoutConfig.thermal(),
    language="english",
    faker_locale="en_US",
    direction="ltr",
    thermal_font="noto-sans-mono",
)
receipt = ReceiptGenerator(config).generate(seed=42)
```

`--thermal-font`, `--restaurant-font`, `--produce-font`, and `--infinite-font`
correspond to the matching layout. Python callers can also use `legacy_font`
and `classic_font` after configuring `language="english"`.
Fast-food keeps `--fast-food-font` and `FastFoodConfig.font`; `auto` preserves
the original sampler and `diverse` opts into the expanded seeded pool. Infinite layouts
sample English faces with `--infinite-font auto`; Hebrew designs keep their
existing `font_index` selection. Pin `--language english` when choosing one
explicit infinite font. All font files are bundled, so font selection works
offline without installing fonts on the host.

This change adds English selectors only. Hebrew rendering and its existing
font choices are unchanged; Hebrew font diversity was not evaluated for this
PR. The shared glyph check still validates Hebrew text against whichever font
the existing Hebrew behavior selects. English `legacy` and `classic` selection
is available in the Python API by setting `language="english"`,
`faker_locale="en_US"`, and `direction="ltr"`; the CLI keeps `--language`
limited to `infinite` for backward compatibility.

The additional Noto Sans Mono files are from the [Google Fonts Noto Sans Mono
repository](https://github.com/google/fonts/tree/main/ofl/notosansmono) and
are distributed under the SIL Open Font License 1.1; the original license is
bundled beside the font. Existing bundled Till Mono, Till Check Mono, IBM Plex
Mono, Share Tech Mono, Assistant, Heebo, David Libre, and Alef files retain
their original source notices; OFL files are bundled beside those fonts.
VT323 and Spleen 8x16 were reviewed in the English visual comparison and
excluded because their dense or pixel display forms reduce legibility at
receipt sizes. Thermal Sans Mono
was excluded pending a separate review of its GPL-2.0 license and unfinished
glyph coverage.

Matched clean and degraded examples, including identical fictional content
and aligned glyph crops, are in
[docs/font-comparison](docs/font-comparison/README.md). These are synthetic
receipts, generated with ReceiptGen's normal synthetic-output safeguards.
