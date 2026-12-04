# Font comparison sheet

The sheet compares the same fictional transaction and five line items rendered
with each English typeface. Each font is paired with a clean render and a
degraded render; the line above each pair shows identical Latin, numeric, and
currency glyphs for direct visual comparison.

- english.png: US thermal grocery layout.
- english.json: seed, settings, exact fictional receipt data, candidate font
  names, and degradation parameters.

Noto Sans Mono was added because it remains legible at receipt size and aligns
numeric columns. VT323 and Spleen 8x16 were excluded because their display-sized
or pixel forms become too small or dense at typical receipt sizes. Thermal Sans
Mono was not added: its upstream repository lists unfinished glyphs and a
GPL-2.0 license that needs a separate redistribution review.

Hebrew font selection was not evaluated or expanded in this change. Replay
seed: 73421. The comparison script is
[scripts/font_comparison.py](../../scripts/font_comparison.py). It requires the
bundled project dependencies and downloads the comparison-only VT323 and Spleen
fonts from their official repositories. The runtime package itself uses only
bundled fonts and works offline.
