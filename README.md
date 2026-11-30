# ReceiptGen

Generate realistic synthetic Israeli supermarket receipts as images — for
datasets, demos, OCR pipelines, and tests that need a plausible document
without touching anyone's real data.

Every value is invented. The project ships a Hebrew product catalogue, store
names, and fonts; a receipt is laid out with Pillow and Raqm (correct Hebrew
shaping and right-to-left order), then rendered as a grayscale image.

![Sample receipt](docs/sample.png)

## Quick start

Requires [uv](https://docs.astral.sh/uv/). The repository pins Python 3.15 in
`.python-version`, because the Pillow wheels for 3.11–3.14 on macOS ship
without Raqm (see Notes). `uv` will fetch that interpreter automatically.

```bash
uv sync
uv run receiptgen
```

That writes `output/receipt-001.png`. A small batch with fixed seeds:

```bash
uv run receiptgen -n 5 --seed 42 --degrade --json
```

```text
output/receipt-001.png  448x1007  6 items  seed=42
...
```

Open the folder and look. `--json` also writes `receipt-001.json` with the
store, line items, totals, barcode, and the seed that produced them.

### CLI options

| Option | Meaning |
| --- | --- |
| `-o, --out PATH` | Output file, or directory when `--count > 1` (default `output/`) |
| `-n, --count N` | Number of receipts (default `1`) |
| `--seed N` | Base seed; the same seed reproduces the same batch |
| `--width PX` | Image width in pixels (default `448`) |
| `--json` | Write a JSON sidecar next to each image |
| `--degrade` | Add rotation, blur, noise, and JPEG artefacts |
| `--format png\|jpeg\|pdf` | Output format; inferred from the suffix otherwise |
| `-q, --quiet` | Suppress per-file summaries |

## Library use

```python
from receiptgen import ReceiptConfig, ReceiptGenerator

generator = ReceiptGenerator(ReceiptConfig(width=448, max_items=6), seed=7)
receipt = generator.generate()

receipt.image.save("receipt.png")
receipt.save_metadata("receipt.png")
print(receipt.data.total)
```

`generate()` without a seed advances an internal counter, so a batch never
repeats. `generate(seed=123)` is reproducible: the same values and a
pixel-identical image for a given Pillow and font build.

Useful configuration fields:

| Field | Default | Notes |
| --- | --- | --- |
| `width` | `448` | Base font size scales from this |
| `min_height` | `260` | Prevents very short receipts |
| `vat_rate` | `0.18` | Added on top of the item subtotal |
| `min_items` / `max_items` | `3` / `8` | Line-item count range |
| `language` | `"hebrew"` | Selects the resource folder |
| `max_product_name_length` | `20` | Longer catalogue names are skipped |
| `currency` | `ש״ח` | Printed in the table header |

The data model is plain dataclasses (`receipt.data.as_dict()` is JSON-ready),
so labels can be written without decoding pixels.

## How it is organised

```text
src/receiptgen/
├── config.py       validated settings (frozen dataclass)
├── assets.py       product/store catalogues and the font palette
├── identifiers.py  seeded dates, phone numbers, codes, barcodes
├── models.py       LineItem and ReceiptData (no rendering)
├── canvas.py       image, flowing cursor, RTL text, barcode, crop
├── renderer.py     visual sections: header, items, totals, footer
├── generator.py    builds consistent data, then renders it
├── degrade.py      optional Pillow-only scanner effects
├── cli.py          argparse front end
└── resources/      fonts + catalogues, shipped as package data
```

Each layer only knows about the one below it. `models.py` has no Pillow
imports; `canvas.py` has no receipt semantics; `renderer.py` has no randomness.
That separation is what makes the tests fast and the output reproducible.

## Tests

```bash
uv run pytest
uv run ruff check .
```

The suite covers seeded determinism, totals arithmetic, RTL anchoring, canvas
growth and cropping, catalogue cleaning, degradation, and the CLI end to end
(including that generation never writes stray files into the working directory).

## Notes

- **Hebrew shaping** relies on Raqm. On macOS, the Pillow 13 wheels for Python
  3.11–3.14 are built without it, so the project pins 3.15; elsewhere install
  a Pillow wheel with Raqm, or `libraqm` and rebuild. `Canvas` raises a clear
  error rather than rendering broken text if Raqm is missing.
- **Fonts** are bundled from the original project and keep their own licences.
  Several are proprietary (Arial, Calibri, Gisha, Levenim). Replace them with
  open-licensed fonts before redistributing this repository as a product.
- The project started life as a Google Colab notebook with hardcoded `/content`
  paths. This rewrite removes those, but the receipt copy and layout still
  follow the original.
