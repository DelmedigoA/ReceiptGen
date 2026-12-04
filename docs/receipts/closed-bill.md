# Closed bill

`closed-bill` is a flat English café bill with an itemized order and cash
closeout. Its rows and printed totals come from the same seeded transaction.

```sh
uv run receiptgen --layout closed-bill --seed 3850 --items 5 \
  --no-noise --no-rotation --json -o output/closed-bill.png
```

The JSON sidecar records the matching receipt data. Noise and rotation are
optional document effects and are disabled by default.
