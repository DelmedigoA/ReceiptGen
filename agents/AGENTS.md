# Receipt Dataset & Layout Agents

This folder is for agents that extend ReceiptGen with layouts learned from real
receipt photographs. Read the repository-level [`AGENTS.md`](../AGENTS.md)
first; it covers environment, commands, and package conventions.

The companion workflow is
[`skills/receipt-layouts/SKILL.md`](skills/receipt-layouts/SKILL.md). Load it
before proposing or changing a layout.

For bundled product and store lists, merchant profiles, or a new language,
use [`skills/receipt-datasets/SKILL.md`](skills/receipt-datasets/SKILL.md).

## Mission

Turn a receipt-photo dataset into a new, reproducible ReceiptGen template:

1. Use the supplied reference or select a receipt from the Hugging Face dataset
   before proposing a layout family.
2. Measure its anatomy, typography, and paper/photo artifacts.
3. Implement the template without changing existing seeded output.
4. Keep the default flat with scanner noise and rotation. The camera pass is
   only available for the fast-food family and reuses the bundled light-wood
   tabletop. Do not add a new surface.
5. Prove the result with tests, a contact sheet, and a documentation image.

## Source dataset

[`docjay131/receipts-ocr-dataset`](https://huggingface.co/datasets/docjay131/receipts-ocr-dataset)

- The fast-food preset references train row 20 (zero-based) for the pickup
  number, combo rows, yellow edge print, stickers, and reverse-side show-through.
- 230 English/US receipt photographs, 39.1 MB, MIT license.
- One `train` split with two columns:
  - `image`: JPEG bytes (the Hugging Face viewer also exposes width/height).
  - `text`: a JSON string extracted by Gemini.
- The labels are model-generated, not ground truth. Names, dates, quantities,
  and totals can be wrong. Use them to understand structure, not as a source of
  truth for arithmetic.
- The photos cover grocery, restaurant, fast food, pharmacy, and convenience
  layouts. Most labels are `Restaurant` or `null`, so do not rely on the
  `category` field alone.

### Schema

```json
{
  "merchantName": "string",
  "merchantAddress": "string or null",
  "date": "YYYY-MM-DD",
  "time": "HH:MM or null",
  "receiptNumber": "string or null",
  "items": [
    {
      "name": "string",
      "quantity": 1,
      "unitPrice": 2.18,
      "totalPrice": 2.18
    }
  ],
  "subtotal": 0.0,
  "tax": 0.0,
  "tip": 0.0,
  "total": 0.0,
  "paymentMethod": "string or null",
  "category": "string or null"
}
```

## Access

Cache dataset images and the parquet file under the session temporary directory,
for example `/tmp/receipts-ocr/`. For a user-approved imitation, retain only
the exact reference used, with its provenance and the verified replay bundle in
`assets/imitations/<family>/`. Follow the receipt-layouts skill for approval.

```bash
mkdir -p /tmp/receipts-ocr
curl -L -o /tmp/receipts-ocr/train.parquet \
  "https://huggingface.co/datasets/docjay131/receipts-ocr-dataset/resolve/main/data/train-00000-of-00001.parquet"
```

Read it with the project environment plus ephemeral pandas/pyarrow:

```bash
cd receiptgen
uv run --with pandas --with pyarrow python - <<'PY'
import pandas as pd

frame = pd.read_parquet("/tmp/receipts-ocr/train.parquet")
print(frame.shape, frame.columns.tolist())
print(frame.loc[0, "text"][:400])
PY
```

The `image` cell is a dict with `bytes` and `path` keys. Decode it with
`io.BytesIO(row["image"]["bytes"])`.

Alternatively, use the `datasets` library:

```python
from datasets import load_dataset

dataset = load_dataset("docjay131/receipts-ocr-dataset", split="train")
print(dataset[0]["text"])
dataset[0]["image"].show()
```

## Inspection workflow

### 1. Build a contact sheet

When discovering a family, sample at least 12 images across the dataset and
label each tile with its row index and merchant. A requested imitation or
transfer trial can use the single supplied image as its target.

```bash
cd receiptgen
uv run --with pandas --with pyarrow python - <<'PY'
import io
import json
from pathlib import Path

import pandas as pd
from PIL import Image, ImageDraw

frame = pd.read_parquet("/tmp/receipts-ocr/train.parquet")
out = Path("/tmp/receipts-ocr/contact.png")
thumb_width, thumb_height = 240, 340
columns, rows = 4, 3
sheet = Image.new("RGB", (columns * thumb_width, rows * (thumb_height + 22)), "white")
draw = ImageDraw.Draw(sheet)

sample_count = min(len(frame), columns * rows)
indices = [
    round(tile * (len(frame) - 1) / max(sample_count - 1, 1))
    for tile in range(sample_count)
]
for tile, index in enumerate(indices):
    raw = frame.loc[index, "image"]["bytes"]
    photo = Image.open(io.BytesIO(raw)).convert("RGB")
    photo.thumbnail((thumb_width, thumb_height))
    x = (tile % columns) * thumb_width
    y = (tile // columns) * (thumb_height + 22)
    sheet.paste(photo, (x, y))
    label = json.loads(frame.loc[index, "text"]).get("merchantName") or "?"
    draw.text((x + 4, y + thumb_height + 4), f"{index}: {label[:30]}", fill="black")

sheet.save(out)
print(out)
PY
```

Open the sheet and look for repeated structures, not individual brands.

### 2. Read the image, then the label

For every candidate layout, write down what you actually see:

- Header: centered or left; logo; one or two lines; all caps.
- Contact block: address, phone, website, tax ID; line order.
- Transaction block: date/time row, store/register/trans IDs, cashier.
- Item table: columns, indentation, quantity detail lines, currency format.
- Totals: subtotal, tax label and rate, total, item count, savings.
- Payment: cash, card brand, last four digits, change.
- Footer: thank-you lines, return policy, survey text, barcode.
- Paper: width-to-height ratio, margins, font, ink density, fold lines.
- Photo: surface, perspective, lighting, shadow, paper curl, JPEG quality.

Then compare with `text`. If the label and the pixels disagree, trust the
pixels. Gemini frequently misses quantity lines, tax, and payment rows.

The only bundled surface is the fast-food light-wood tabletop. Do not copy a
reference's tabletop or add scene props; every other family stays flat by
default.

### 3. Measure proportions

Use pixels, not guesses:

```python
import io
import pandas as pd
from PIL import Image

frame = pd.read_parquet("/tmp/receipts-ocr/train.parquet")
photo = Image.open(io.BytesIO(frame.loc[0, "image"]["bytes"]))
print(photo.size)
# Open the image and record the paper bounding box, then divide by its width:
# header_height / paper_width, margin / paper_width, item_row_height / paper_width
```

ReceiptGen's thermal preset uses a 360-420 px paper width, a 4.5% horizontal
margin, and text sizes sampled from `width // 28..32`. Match those proportions
instead of copying absolute pixel values from a 3000 px photo.

## Layout taxonomy

| Family | Header | Item table | Totals | Footer | Notes |
| --- | --- | --- | --- | --- | --- |
| US grocery thermal | Centered store, address, phone | Name left, price right; multiplier line below | SUBTOTAL, TAX rate, TOTAL | Payment, thank-you, barcode | Narrow paper, monospaced font, faded ink |
| US restaurant | Centered or logo | Qty, description, price; modifiers indented | Subtotal, tax, tip, total | Card slip, signature line | Wider paper, proportional font |
| US fast food | Logo/name | Short codes, single price column | Total only or tax + total | Order number, survey | High contrast, few line items |
| Pharmacy | Name + RX block | Rx number, description, qty, price | Insurance, copay, total | Pharmacist, warnings | Dense small print, multiple columns |
| Convenience/gas | Name + address | Short codes, gallon/unit rows | Tax, total | Pump number, barcode | Very narrow paper, large gaps |
| Israeli supermarket | Date first or store first | Code, name, weighed/unit columns | Subtotal, VAT, total | Barcode, receipt ID, checkout | RTL Hebrew, `₪`, existing presets |

Do not mix families in one preset. A new family gets its own `LayoutPreset`,
section tuple, resources, and tests.

## Implementation map

| Concern | File | What to change |
| --- | --- | --- |
| Preset and sections | `src/receiptgen/layout.py` | Add `LayoutPreset`, section tuple, `_PRESET_DEFAULTS`, `LayoutConfig` factory |
| Content rules | `src/receiptgen/content.py` | Dates, phones, item pricing, payment labels, totals |
| Drawing | `src/receiptgen/renderer.py` | Add a branch per section or a dedicated draw method |
| Primitives | `src/receiptgen/canvas.py` | Add only reusable text/rule/barcode helpers |
| Resources | `src/receiptgen/resources/<language>/` | `fonts/*.ttf`, `products/names.txt`, `stores/names.txt` |
| Photo pass | `src/receiptgen/photo.py` | Paper color, bend, shadows, lighting, JPEG finish |
| Backgrounds | `src/receiptgen/backgrounds.py` | Bundled light-wood tabletop; the only surface, with no procedural backgrounds |
| Settings | `src/receiptgen/config.py` | `PhotoConfig`, layout overrides |
| CLI | `src/receiptgen/cli.py` | Preset choice, language defaults, photo flags |
| Tests | `tests/` | Layout, content, rendering, photo, CLI |

### Guardrails

- Keep `RANDOM_PRESETS = (LEGACY, CLASSIC)`. New templates are opt-in so old
  seeds and datasets stay stable.
- Never change an existing draw order, RNG call, or font size to "fix" a new
  layout. Branch on the preset instead.
- Preserve Hebrew RTL shaping. Do not run the English font through an RTL
  direction or vice versa.
- Do not copy merchant logos, trademarks, or real loyalty numbers. Use the
  synthetic catalogues.
- Keep the dataset out of git. Record the URL and row for retained references.
- The dataset is MIT, but check the license of any external code or assets
  before copying them. Augraphy is pinned to a git commit for a NumPy fix.
- SynthDoG and `albertobarnabo/synthetic-receipts-ocr` are design references,
  not runtime dependencies. Reimplement the idea with the existing Pillow and
  NumPy stack unless a dependency is explicitly approved. The reference
  pipeline is Apache-2.0; verify the license of any code or assets you copy.

## Photo-realism checklist

Only the fast-food family uses the camera pass. Every other family renders flat
with scanner noise and rotation. Reuse the bundled light-wood tabletop in
fast-food; never add a new surface or scene props.

- [ ] Paper is warm off-white, not pure white.
- [ ] Ink is dark brown/grey and fades in bands.
- [ ] The page bends; edges are not perfectly straight.
- [ ] A contact shadow sits under the paper; a softer cast shadow falls away.
- [ ] Lighting is uneven across the sheet, with a highlight and a vignette.
- [ ] The scene uses the bundled light-wood tabletop, with no new surface or props.
- [ ] Fold creases cross the print without breaking legibility.
- [ ] The final image has mild blur, grain, and JPEG compression.
- [ ] Text remains readable after all effects.

Do not stack scanner noise and the photo pass. For fast-food, `ReceiptGenerator`
applies scanner noise to the receipt inside the camera pass and skips the
separate rotation.

## Verification

Run from `receiptgen/`:

```bash
uv run ruff format .
uv run ruff check .
uv run pytest -q
```

Then render a contact sheet of at least 8 seeds and inspect it at full size.
Check that:

- Existing `legacy` and `classic` seeds still produce identical images.
- The new preset is opt-in and documented.
- The JSON totals match the printed rows.
- The photo pass is deterministic for a seed.
- The image is readable at thumbnail size and at 100%.

## Definition of done

- New preset, sections, resources, renderer, CLI, and tests cover every
  supported language.
- Existing tests pass without updating expected seeded output.
- Non-fast-food presets render flat by default; no new background or tabletop
  is added.
- `README.md` documents the preset and links an example image and matching
  JSON for each supported language.
- The original and candidate are shown together for review. After approval,
  `assets/imitations/<family>/` contains the original, render, and replay bundle.
- The skill's worked example and checklist remain accurate.
