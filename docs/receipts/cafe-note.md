# Café note

`cafe-note` is a compact English café check with a centered merchant heading,
three item rows, and a concise payment closeout. The layout uses fixed paper
geometry and seed-derived transaction values.

```sh
uv run receiptgen --layout cafe-note --seed 62 --no-noise --no-rotation \
  --json -o output/cafe-note.png
```

The matching JSON is written beside the PNG. Add `--noise` or `--rotation` to
opt into document-level degradation or page transforms.
