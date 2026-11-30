# ReceiptGen

Generate synthetic Israeli supermarket receipts as images with matching
structured metadata. Each receipt gets a randomized but realistic layout:
page size, text size, font, section template, line items, spacing, and optional
scanner noise.

Two templates are built in:

- `legacy`: date-first, large store heading, weighed/unit product rows, receipt
  metadata below the barcode. Matches the original notebook/dataset style.
- `classic`: store-first, contact block, metadata block, and the original
  single-receipt item table.

By default the generator picks a template and page geometry at random. Use
`LayoutConfig.classic()` for the fixed 448x888 layout or `LayoutConfig.legacy()`
for the notebook template with randomized geometry.

## Install

Requires Python 3.11 or newer. On macOS, Python 3.15 is recommended because its
Pillow wheels include Raqm, which is needed for correct Hebrew shaping.

```bash
uv sync                 # from a checkout
# or
pip install -e .        # editable install
```

The package installs a `receiptgen` command and a Python API.

## Command line

```bash
receiptgen                                  # output/receipt-001.png, noisy
receiptgen --no-noise                       # clean render
receiptgen --layout classic                 # fixed 448x888 classic template
receiptgen --layout legacy                  # dataset-style template only
receiptgen -n 20 --seed 7 -o batch/         # reproducible noisy batch
receiptgen --shuffle-sections 0.25          # occasionally reorder sections
receiptgen -o receipt.png --json            # one file plus receipt.json
receiptgen -o receipt.pdf --no-noise        # PNG, JPEG, and PDF are supported
receiptgen --help
```

Without `-o`, files are written to `output/`. A path with a supported suffix is
treated as one file; any other path is treated as a directory. Folder output is
numbered `receipt-001.png`, `receipt-002.png`, and so on.

| Option | Default | Purpose |
| --- | --- | --- |
| `-o, --out` | `output/` | Output file or batch directory |
| `-n, --count` | `1` | Number of receipts |
| `--seed` | random | Base seed; reproduces a batch |
| `--width` | sampled | Exact image width override |
| `--layout` | `random` | `random`, `classic`, or `legacy` template |
| `--shuffle-sections` | `0.0` | Probability of reordering sections |
| `--noise / --no-noise` | enabled | Toggle scanner noise |
| `--noise-probability` | `0.4` | Probability of the four ink effects |
| `--json` | off | Write a JSON metadata sidecar |
| `--format` | inferred | `png`, `jpeg`, or `pdf` |
| `-q, --quiet` | off | Hide per-file summaries |

## Python API

```python
from receiptgen import NoiseConfig, ReceiptConfig, ReceiptGenerator

config = ReceiptConfig(noise=NoiseConfig(enabled=False))
receipt = ReceiptGenerator(config, seed=7).generate()

receipt.save("receipt.png")
receipt.save_metadata("receipt.png")
print(receipt.layout.preset, receipt.layout.width, receipt.layout.text_size)
print(receipt.data.store, receipt.data.total)
```

`generator.generate()` without a seed takes the next seed from the generator's
counter, so a batch never repeats. Passing a seed always reproduces the same
image, layout, and data. For a one-shot call, use `generate_receipt(seed=7)`.

The result contains:

- `image`: a Pillow image.
- `data`: a validated `ReceiptData` model with store, contact details, items,
  subtotal, VAT, total, and barcode.
- `layout`: the concrete page geometry and section order used for the image.
- `seed` and `noisy`: how the receipt was produced.

Save directly with format inference:

```python
receipt.save("out/receipt.png")
receipt.save("out/receipt.jpg")  # converted to RGB automatically
receipt.save("out/receipt.pdf")
receipt.save("out/receipt.data", format="png")
```

`receipt.save_metadata(path)` writes a `.json` file next to the image with the
same data plus the seed, layout, and output name.

## Layouts

`LayoutConfig` controls randomization:

```python
from receiptgen import IntRange, LayoutConfig, LayoutPreset, ReceiptConfig

layout = LayoutConfig(
    preset=LayoutPreset.LEGACY,
    width=IntRange(360, 420),
    height=IntRange(850, 1000),
    text_size_divisor=IntRange(30, 34),
    shuffle_probability=0.0,
    include_probability=1.0,
)
config = ReceiptConfig(layout=layout)
```

- `LayoutConfig()` is the default: a random preset and randomized geometry.
- `LayoutConfig.classic()` fixes 448x888 and the classic section order.
- `LayoutConfig.legacy()` uses the dataset-style template with randomized size.
- `shuffle_probability` reorders sections; totals remain correct because data is
  generated before drawing.
- `include_probability` can omit sections for sparse receipts.
- `ReceiptConfig(width=..., height=..., text_size=...)` are optional exact
  overrides on top of the sampled layout.

To reuse one page layout for several invoices, sample it once:

```python
generator = ReceiptGenerator(config, seed=1)
layout = generator.sample_layout(seed=0)
for index in range(10):
    receipt = generator.generate(seed=index, layout=layout)
```

Or construct a concrete layout directly:

```python
from receiptgen import LEGACY_SECTIONS, Layout, LayoutPreset

layout = Layout(
    preset=LayoutPreset.LEGACY,
    width=380,
    height=900,
    text_size=12,
    sections=LEGACY_SECTIONS,
)
receipt = generator.generate(seed=1, layout=layout)
```

Product and store names are replaceable without touching layout code:

```python
from receiptgen import Catalog, FontBook, ReceiptConfig, ReceiptGenerator

catalog = Catalog(
    products=("קפה", "לחם", "חלב"),
    stores=("המכולת שלי",),
)
fonts = FontBook.load("hebrew")
config = ReceiptConfig(min_items=3, max_items=6, vat_rate=0.17)
generator = ReceiptGenerator(config, seed=1, catalog=catalog, fonts=fonts)
```

## Noise

Noise is Augraphy's original ink pipeline (`NoiseTexturize`, `Scribbles`,
`NoisyLines`, `DirtyDrum`, `Letterpress`). Set `NoiseConfig(enabled=False)` to
skip it, or adjust `probability` and `letterpress_probability`. The same receipt
seed always derives the same noise seed; set `NoiseConfig(seed=...)` to control
it separately. To use a different degradation pipeline, disable built-in noise
and post-process `receipt.image` yourself. You can also apply the bundled
pipeline directly:

```python
from receiptgen import NoiseConfig, ReceiptConfig, apply_noise, generate_receipt

clean = generate_receipt(ReceiptConfig(noise=NoiseConfig(enabled=False)), seed=7)
noisy = apply_noise(clean.image, NoiseConfig(probability=0.2), seed=3)
noisy.save("custom-noise.png")
```

## Development

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

Tests cover configuration, layouts, catalogues, identifiers, drawing, cropping,
noise, determinism, metadata, file formats, and the CLI.
