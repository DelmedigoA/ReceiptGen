# Bilingual receipt review

These presets use fictional merchants and transactions. The example images
are draft candidates for visual review. The reference photographs are kept
outside the repository.

| Layout | Reference and variation | Seed | `--items` |
| --- | --- | ---: | ---: |
| `settled-ticket` | [Settled restaurant ticket](settled-ticket.md) | 208 | 2 |
| `split-seat` | [Split-by-seat restaurant check](split-seat.md) | 50 | 5 |
| `grocery-vat` | [Grocery VAT invoice](grocery-vat.md) | 13 | 14 |
| `cafe-note` | [French café receipt](cafe-note.md) | 62 | 3 |
| `closed-bill` | [Crêperie closed bill](closed-bill.md) | 3850 | 5 |
| `tea-bar` | [Singapore tea-bar queue ticket](tea-bar.md) | 22 | 1 |

From the repository root, use the preset, seed, and item count above. Set
`language` to `english` or `hebrew` to reproduce each image and JSON pair.

```sh
layout=split-seat
language=hebrew
seed=50
items=5
uv run --locked receiptgen --layout "$layout" --language "$language" \
  --seed "$seed" --items "$items" --no-photo --no-noise --no-rotation \
  --json -o "$language.png"
```

The console and Python API use the same presets. For example, Python callers
can use `ReceiptConfig(layout=LayoutConfig.split_seat(), language="hebrew")`
with `ReceiptGenerator(config).generate(seed=50)`.

The camera example uses the existing light-wood tabletop. It is replayed with
`--layout closed-bill --language english --seed 3850 --items 5 --photo
--no-noise --no-rotation --json -o english-photo.jpg`.
Its [image](../examples/closed-bill/english-photo.jpg) and
[JSON](../examples/closed-bill/english-photo.json) use the same order as the
flat English example.

The [English](../examples/bilingual-receipts/english-variation.png) and
[Hebrew](../examples/bilingual-receipts/hebrew-variation.png) variation
sheets each show eight consecutive seeds per layout. They start at the seed
in the table and use `--items 1-14` with the same flat capture flags.
