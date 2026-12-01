# Hebrew fast-food before and after

All receipts use seed 22. `before` is the English fast-food preset on `main`;
`after-english` applies the wider amount inset to that same preset. `before-hebrew`
was captured at commit `4f3f010` before the inset was widened; `after` is the
current `fast-food-hebrew` preset.

```sh
uv run receiptgen --layout fast-food --seed 22 -o before.jpg
uv run receiptgen --layout fast-food --seed 22 -o after-english.jpg
uv run receiptgen --layout fast-food-hebrew --seed 22 -o after.jpg
```

The flat pair removes the camera pass so the RTL columns are easy to compare:

```sh
uv run receiptgen --layout fast-food --seed 22 --no-photo --no-noise --no-rotation \
  -o before-flat.png
uv run receiptgen --layout fast-food --seed 22 --no-photo --no-noise --no-rotation \
  -o after-english-flat.png
uv run receiptgen --layout fast-food-hebrew --seed 22 --no-photo --no-noise --no-rotation \
  -o after-flat.png
```

Hebrew typography defaults to Assistant. The Hebrew fast-food preset also
supports seeded font selection and explicit overrides; see
[`FONTS.md`](FONTS.md) for the font list, licenses, and comparison replay.
