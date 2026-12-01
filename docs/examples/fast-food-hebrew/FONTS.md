# Hebrew receipt font choices

Assistant is the default typeface for Hebrew receipts. The Hebrew fast-food
preset accepts an explicit face with `--fast-food-font` and offers a seeded
`auto` choice. Choosing a face uses the independent `f"{seed}:font"` random
stream, so it does not change item names, prices, store, or layout choices.

## Font settings

| Setting | Choices | Probability | Reason |
| --- | --- | --- | --- |
| Hebrew default | Assistant Regular | 100% | Humanist proportions read naturally at small thermal-print sizes. |
| Hebrew fast-food `auto` | Assistant, Heebo, Heebo Medium, David Libre, Arial, Gisha, Courier | Equal, 1/7 each | Preserves the previously approved faces, adds Assistant as the preferred natural default, and includes Courier by request. |
| Explicit Hebrew fast-food override | All Hebrew choices accepted by `--fast-food-font` | 100% for the selected face | Keeps typography reproducible and lets callers choose a specific look. |

Alef, Rubik, and Noto Sans Hebrew are available as explicit overrides, but are
not part of the seeded `auto` pool pending visual approval. English-only faces
remain unavailable for the Hebrew preset. Barcode text continues to use
Courier.

## Comparison and replay

The matched comparison uses seed `22`, the Hebrew fast-food layout, a flat
render, and the same 11-item order at 348 px paper width. Only `--fast-food-font`
changes between panels. The crop covers the item names, quantities, and prices.
To reproduce any panel:

```sh
uv run receiptgen --layout fast-food-hebrew --seed 22 \
  --fast-food-font assistant --no-photo --no-noise --no-rotation \
  -o assistant.png
```

The four new font files come from Google Fonts commit
`3be84ecb1cb6f259e6766badc72d86fcb28f5232`. Each is distributed under the SIL
Open Font License 1.1; its license is stored beside the font file.

| Family | Bundled file | Upstream |
| --- | --- | --- |
| Alef | `Alef-Regular.ttf` | [Google Fonts Alef](https://github.com/google/fonts/tree/3be84ecb1cb6f259e6766badc72d86fcb28f5232/ofl/alef) |
| Assistant | `Assistant[wght].ttf` | [Google Fonts Assistant](https://github.com/google/fonts/tree/3be84ecb1cb6f259e6766badc72d86fcb28f5232/ofl/assistant) |
| Rubik | `Rubik[wght].ttf` | [Google Fonts Rubik](https://github.com/google/fonts/tree/3be84ecb1cb6f259e6766badc72d86fcb28f5232/ofl/rubik) |
| Noto Sans Hebrew | `NotoSansHebrew[wdth,wght].ttf` | [Google Fonts Noto Sans Hebrew](https://github.com/google/fonts/tree/3be84ecb1cb6f259e6766badc72d86fcb28f5232/ofl/notosanshebrew) |

Font selection is appearance-only. Defaults are Assistant for Hebrew receipts;
`auto` in the Hebrew fast-food preset is limited to the seven faces listed
above; candidate weights are equal; explicit overrides select one face at
100%; and selection depends only on the receipt seed's `font` stream.
