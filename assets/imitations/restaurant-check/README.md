# Paid restaurant check reference

The source is train row 104 (`receipt-105.jpg`) of the MIT-licensed
[Receipts OCR dataset](https://huggingface.co/datasets/docjay131/receipts-ocr-dataset),
pinned to revision
[`ffb6088ef715689558289378fd26259f02f9910e`](https://huggingface.co/datasets/docjay131/receipts-ocr-dataset/tree/ffb6088ef715689558289378fd26259f02f9910e).
`original.jpg` preserves the downloaded image. Its SHA-256 is
`5ee0e401348501102c245e22ae2caf3b7d8f45469a70858423357adf63563866`.

The approved English candidate is shown in [comparison.png](comparison.png),
which pairs the full paper crop with matched item, totals, and tip/signature
details. The retained [English receipt](english.png) and
[matching JSON](english.json) use seed 104.

## Receipt structure

The layout uses 660 px paper with a centered header, item table, totals, card
authorization, handwritten tip closeout, and signature. Fictional Cinder Fig
Kitchen branding is drawn with the repository's
[`code-drawn-logos` workflow](../../../agents/skills/code-drawn-logos/SKILL.md).
The English receipt uses a bundled font and keeps all payment arithmetic
seeded and consistent. Noise and rotation are optional document effects.

Regenerate the flat sample with:

```sh
uv run receiptgen --layout restaurant-check --seed 104 --items 6 \
  --no-noise --no-rotation --json -o english.png
```
