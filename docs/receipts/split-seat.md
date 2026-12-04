# Split seat

`split-seat` is an English restaurant check that groups ordered items by guest
seat. The guest sections and transaction values are generated from the receipt
seed.

```sh
uv run receiptgen --layout split-seat --seed 22 --no-noise --no-rotation \
  --json -o output/split-seat.png
```

The matching JSON sidecar is written beside the PNG. Enable document noise or
rotation only when a degraded or transformed image is needed.
