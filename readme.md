# ReceiptGen

Generate synthetic Israeli supermarket receipts as images.

This is the original implementation, made runnable outside Google Colab. The
receipt code is unchanged except for the fixes listed below; there is no CLI
framework, dataset export, or rewritten layout.

## Run it

```bash
cd ~/Dev/ReceiptGen
uv sync
uv run python generate.py
open receipt.png
```

For a receipt with the original Augraphy noise (scribbles, noisy lines, dirty
drum, letterpress):

```bash
uv run python generate.py --noise -o receipt-noisy.png
open receipt-noisy.png
```

`generate.py` just calls the methods on the original `Receipt` class in the
order a receipt is built: store, contact details, metadata, item table, totals,
barcode. The noise step is the original `add_noise()` from
`src/transformations/custom_pipeline.py`, applied after the page is rendered.

## What was fixed to make it run on macOS

- `/content/ReceiptGen/...` paths replaced with paths relative to the repository
- `display(self.image)` (Colab only) replaced with `self.image.show()`
- `add_table()` referenced an undefined `product_names`, which crashed every
  time the table was drawn; it now samples names from `self.products`
- `Pillow==9.5.0` could not install on Python 3.15; dependencies are now
  current (`pillow`, `python-barcode`, `faker`, `numpy`)
- `install.sh` no longer calls `apt-get`; it runs `uv sync`

Python 3.15 is pinned in `.python-version` because the Pillow 13 wheels for
older Python versions on macOS ship without Raqm, and Hebrew text then fails to
shape.

## Noise pipeline

`src/transformations/custom_pipeline.py` is kept exactly as it was. It uses
Augraphy (`NoiseTexturize`, `Scribbles`, `NoisyLines`, `DirtyDrum`,
`Letterpress`) and `add_noise(image)` applies it to an image you pass in.

It is wired into `generate.py` behind `--noise`; without the flag, generation is
unchanged. Augraphy is installed from the same git source the original
`requirements.txt` pinned, because the PyPI release crashes in `Scribbles` on
current NumPy.
