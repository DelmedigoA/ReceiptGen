# Receipt layouts

All registered layouts use the same seeded SDK and CLI. The default sampler
chooses among the English receipt families; `infinite` is an explicit
meta-layout. Noise, rotation, and perspective are optional document-level
effects and stay off by default.

See [generated PNG and JSON examples for all 22 layouts](../examples/layouts/README.md).
Fast-food receipts retain their mirrored reverse-side print and vertical edge
legend as ink on the standalone document.
Wrinkles apply to standalone and background versions. The catalog can show the
single approved light-wood tabletop behind any layout.
The background option uses the earlier ReceiptGen photo profile as its baseline:
1.32× paper scale, 0.33 bend, 0.052 margin, 0.38 shadow, 0.075 lighting,
0.16 print fade, 1.0 grain, 0.38 blur, and JPEG quality 90. The fixed profile
also applies a seeded slight perspective and soft paper curl.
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
