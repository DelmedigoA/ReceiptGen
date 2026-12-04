# Retail receipt reference

The source is train row 146 of the MIT-licensed
[Receipts OCR dataset](https://huggingface.co/datasets/docjay131/receipts-ocr-dataset)
at revision `ffb6088ef715689558289378fd26259f02f9910e`.
`original.jpg` preserves the reference image.

The [paper comparison](paper-comparison.jpg) and
[matched print details](matched-crops.jpg) document the English flat layout.
The [seed-2204 PNG](../../../docs/examples/layouts/retail/english.png) and
[matching JSON](../../../docs/examples/layouts/retail/english.json) provide the
current clean sample.

Run the generator with:

```sh
uv run receiptgen --layout retail --seed 24 --items 3 \
  --no-noise --no-rotation --json -o retail.png
```
