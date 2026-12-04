# Settled ticket

`settled-ticket` is an English restaurant receipt with a fixed two-item order,
payment information, and an order number. Generation is seeded and produces a
flat document image with matching JSON.

```sh
uv run receiptgen --layout settled-ticket --seed 22 --no-noise --no-rotation \
  --json -o output/settled-ticket.png
```

Noise and rotation are disabled by default and can be enabled as document-level
options.
