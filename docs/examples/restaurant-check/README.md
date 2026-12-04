# Paid restaurant check

These are opt-in examples of the paid table-service receipt in English and
Hebrew. Both use seed 104 and six items. The printed total is the amount
authorized on the card; the blue 20% tip is added to the handwritten final
total.

```sh
uv run --locked receiptgen --layout restaurant-check --seed 104 --items 6 \
  --no-noise --no-rotation --json -o docs/examples/restaurant-check/english.png
uv run --locked receiptgen --layout restaurant-check-hebrew --seed 104 --items 6 \
  --no-noise --no-rotation --json -o docs/examples/restaurant-check/hebrew.png
```

Scanner noise is off by default for these two presets. `--noise` enables it.
They remain separate from the random sampler and from the infinite layout.
