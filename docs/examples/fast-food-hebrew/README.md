# Hebrew fast-food before and after

Both receipts use seed 22. The before image is the English fast-food preset as
it renders on `main`; `after-english` applies the wider amount inset to that same
preset; `after` is the opt-in `fast-food-hebrew` preset.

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
