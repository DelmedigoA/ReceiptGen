# Paid restaurant check imitation

## Reference and review

The source is `train`, zero-based row 104 (`receipt-105.jpg`) of the MIT-
licensed [Receipt OCR dataset](https://huggingface.co/datasets/docjay131/receipts-ocr-dataset).
The dataset is pinned to revision
[`ffb6088ef715689558289378fd26259f02f9910e`](https://huggingface.co/datasets/docjay131/receipts-ocr-dataset/tree/ffb6088ef715689558289378fd26259f02f9910e).
`original.jpg` preserves the exact downloaded JPEG bytes. SHA-256:
`5ee0e401348501102c245e22ae2caf3b7d8f45469a70858423357adf63563866`.

The conversation reviewed the seed-104 candidate and then asked us to open a PR
for it. The user requested no ImageGen, no scene background, no scanner noise,
and repository-native logo/mockup resources. The implementation comparison is
`comparison.png`; it includes the full paper crop and matched item, totals, and
tip/signature details. The original and both language renders are stored
alongside it. `docs/examples/restaurant-check/variation-batch.png` records the
eight-seed English batch reviewed for receipt length and margin behavior.

## Receipt structure and variation

The paid check is opt-in and supports English LTR and Hebrew RTL. Both use the
same US dollar market and 8.875% tax rate. The existing unpaid `restaurant`
preset and its JSON schema remain unchanged.

| Component | Default and choices | Probability / dependency | Reason |
| --- | --- | --- | --- |
| Paper and section order | Fixed 660 px wide; header, table/date, items, totals, card authorization, handwritten closeout, signature | Always; item count changes page height | Preserves the reference's centered table-check hierarchy and footer placement |
| Merchant mark and name | Fixed fictional Cinder Fig Kitchen mark/name in English; localized merchant name in Hebrew | Always paired | Keeps the original code-drawn fig mark consistent with the merchant |
| Typography | Bundled Assistant variable font, regular and bold weights; `ReceiptGenerator(fonts=...)` remains the explicit override | Fixed by default | One bundled face keeps the type hierarchy consistent and supports Hebrew glyph shaping |
| Menu lines | 2–7 unit items, sampled with replacement from the language menu; unit prices range from $6.50 to $26.50 in $0.50 steps | Seeded; independent card digits use a separate `restaurant-check:card` stream | Allows realistic receipt length and menu variation without changing the receipt family |
| Tax and printed total | 8.875%; total is subtotal plus rounded tax | Always; USD | Matches the approved US-market sample arithmetic |
| Tip and final total | 20% of subtotal, rounded half-up; final total is printed total plus tip | Always; final total depends on the item basket | Represents a completed paid check with one unambiguous tip calculation |
| Card tender | VISA; four fictional last digits from the card stream | Always; last digits are seed-derived | Keeps authorization data fictional and repeatable |
| Blue pen marks | Tip and final amount use original path geometry; signature uses deterministic seed-derived jitter | Always; geometry and ink color fixed, small stroke jitter varies by receipt id | Reproduces the source's handwritten closeout without copying its signature |
| Background and scanner effects | White receipt paper; no scene/tabletop or noise by default | Fixed; noise can be enabled explicitly with `--noise` | Follows the requested clean mockup and keeps the print legible |

The logo is drawn with the repository's Pillow code-drawn-logo workflow by
[`scripts/draw_cinder_fig_logo.py`](../../../scripts/draw_cinder_fig_logo.py).
The typeface is
[`Assistant[wght].ttf`](../../../src/receiptgen/resources/hebrew/fast_food/fonts/Assistant%5Bwght%5D.ttf),
distributed under the adjacent SIL Open Font License 1.1.

## Examples and replay

The English and Hebrew example PNG files each have a matching JSON sidecar.
Replay inputs are captured separately for both language variants under
`replay-english/` and `replay-hebrew/`. From the repository root:

```sh
uv run --locked python agents/skills/receipt-layouts/scripts/replay.py verify \
  --inputs assets/imitations/restaurant-check/replay-english \
  --reference assets/imitations/restaurant-check/original.jpg \
  --candidate assets/imitations/restaurant-check/english.png
uv run --locked python agents/skills/receipt-layouts/scripts/replay.py verify \
  --inputs assets/imitations/restaurant-check/replay-hebrew \
  --reference assets/imitations/restaurant-check/original.jpg \
  --candidate assets/imitations/restaurant-check/hebrew.png
```
