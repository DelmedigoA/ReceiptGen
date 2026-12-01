# Fast-food imitation

The original is train row 20 (zero-based) of the MIT-licensed
[receipts OCR dataset](https://huggingface.co/datasets/docjay131/receipts-ocr-dataset).
`original.jpg` preserves the extracted image bytes.

The user approved the seed-22 candidate shown in [comparison.png](comparison.png)
on December 1, 2026. The synthetic order is in [fast-food.json](fast-food.json).
The comparison matches the paper width at the center of the item block.

The [recipe](recipe.json) records the source archive, assets, settings, and
runtime. The archive includes the exact renderer and lockfile used for this
example. From the repository root, verify the saved image and receipt data
against a fresh run:

```sh
uv run --locked python agents/skills/receipt-layouts/scripts/replay.py verify \
  --inputs assets/imitations/fast-food \
  --reference assets/imitations/fast-food/original.jpg \
  --candidate assets/imitations/fast-food/fast-food.jpg
```
