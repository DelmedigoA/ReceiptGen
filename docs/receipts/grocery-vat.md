# Grocery VAT

`grocery-vat` is an English grocery receipt with an itemized basket, separate
VAT breakdown, and checkout closeout. The preset uses one seeded transaction to
build the image and metadata.

```sh
uv run receiptgen --layout grocery-vat --seed 13 --items 14 \
  --no-noise --no-rotation --json -o output/grocery-vat.png
```

The matching JSON is written beside the image. The flat document can be
augmented with noise or rotation by enabling those options explicitly.
