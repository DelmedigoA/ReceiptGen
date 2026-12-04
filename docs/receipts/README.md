# Receipt layouts

All registered layouts use the same seeded SDK and CLI. The default sampler
chooses among the English receipt families; `infinite` is an explicit
meta-layout. Noise, rotation, and perspective are optional document-level
effects and stay off by default.

See [generated PNG and JSON examples for all 22 layouts](../examples/layouts/README.md).
The focused design guides cover [café note](cafe-note.md), [closed bill](closed-bill.md),
[grocery VAT](grocery-vat.md), [settled ticket](settled-ticket.md),
[split seat](split-seat.md), and [tea bar](tea-bar.md).

Generate a family with a fixed seed:

```sh
uv run receiptgen --layout tea-bar --seed 22 --no-noise --no-rotation \
  --json -o output/tea-bar.png
```

Use `uv run receiptgen --help` to see every registered layout. The web catalog
is served at `/catalog/` beside the main UI.
