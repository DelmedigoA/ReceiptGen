# Retail receipt reference and replay

The reference is the original JPEG from [train row 146](https://huggingface.co/datasets/docjay131/receipts-ocr-dataset/viewer/default/train?row=146)
of the MIT-licensed `docjay131/receipts-ocr-dataset` at revision
`ffb6088ef715689558289378fd26259f02f9910e`.

- [Seed-24 paper comparison](paper-comparison.jpg)
- [Matched print details](matched-crops.jpg)
- [Rendered seeds 24–31 in both languages](paper-batch.jpg)

The comparison uses the paper before compositing. The replay captures the
English seed-24 JPEG exported by the CLI, with three items and scanner
noise and rotation disabled. The preset uses its photo pass by default.
The [Hebrew JPEG](../../../docs/examples/retail/retail-hebrew.jpg) and
[matching JSON](../../../docs/examples/retail/retail-hebrew.json) use the same
settings with `--language hebrew`.

Paper creases are centered near 23%, 46%, and 72% of the paper height. Their
seeded variation is ±2.6 percentage points in height, ±0.07 in slope, and
0.76–1.25 in strength before multiplication by the bend setting. Each
lower corner has equal probability of lifting. The Augraphy light center
is sampled from 5–15% of frame height and its direction from −14° to 14°.
Defaults are 0.50 for bend, 0.46 for lighting, and 0.05 for the crop margin.
Fold placement and lighting use separate seed streams.

Run the verified replay from the repository root.

```sh
uv run --locked python agents/skills/receipt-layouts/scripts/replay.py verify \
  --inputs assets/imitations/retail \
  --candidate assets/imitations/retail/retail-english.jpg \
  --reference assets/imitations/retail/original.jpg
```
