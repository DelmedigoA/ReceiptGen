# Restaurant check imitation

The original is train row 6 (zero-based) of the MIT-licensed
[receipts OCR dataset](https://huggingface.co/datasets/docjay131/receipts-ocr-dataset).
`original.jpg` preserves the extracted JPEG bytes.

The user approved the [seed-6 comparison](comparison.png) on December 1, 2026
after reviewing the monospaced thermal-printer font. The fictional order has
three items, an unpaid balance, and pre-tax gratuity suggestions.
[Receipt data](restaurant.json)

Till Check Mono is an unslashed-zero derivative of Till Mono v2.1.1. The archive
includes the exact font and its SIL Open Font License. [Till Mono release](https://github.com/thijsvos/till-fonts/releases/tag/v2.1.1)

## Replay

Use uv 0.13.9 and the platform recorded in the [recipe](recipe.json).
From the repository root:

```sh
uv run --locked python agents/skills/receipt-layouts/scripts/replay.py verify \
  --inputs assets/imitations/restaurant \
  --reference assets/imitations/restaurant/original.jpg \
  --candidate assets/imitations/restaurant/restaurant.jpg
```

The independent trial's opt-in restaurant preset is in the source archive.
To generate several varied orders using that version:

```sh
trial_project=$(mktemp -d)
tar -xzf assets/imitations/restaurant/source.tar.gz -C "$trial_project"
uv run --project "$trial_project" --locked --python 3.15.2 receiptgen \
  --layout restaurant --seed 2 --count 5 --json -o "$trial_project/orders"
```
