# Tea bar

`tea-bar` is an English queue ticket with a prominent order number, drink
modifiers, payment, and Singapore GST. Its queue number and receipt number are
independently seeded.

```sh
uv run receiptgen --layout tea-bar --seed 22 --items 1 --no-noise --no-rotation \
  --json -o output/tea-bar.png
```

The matching JSON sidecar is written beside the PNG. Noise, rotation, and
perspective remain optional document-level effects.
