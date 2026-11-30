---
name: receipt-layouts
description: Inspect receipt-photo datasets and implement new ReceiptGen layouts with matching typography, paper, and photo-realistic rendering. Use when adding a receipt family, copying a reference layout, tuning the camera pass, or documenting a new preset.
---

# Receipt Layouts

Use this skill when ReceiptGen needs a new receipt family, a closer copy of a
reference photo, or a more realistic photo pass. The worked example is the
English/US thermal preset in this repository.

## Workflow

```
look -> choose -> measure -> specify -> implement -> render -> compare -> test -> document
```

Do not start with code. Start with images.

## 1. Look at real receipts

Load the dataset and build a contact sheet. See
[`../../AGENTS.md`](../../AGENTS.md) for download commands and the parquet
schema. At minimum:

- Sample 12-20 images across different merchants.
- View them at thumbnail size to spot repeated structure.
- View the chosen image at 100% to inspect type, spacing, and paper.
- Read the `text` JSON, but trust the pixels when they disagree.

Look for the layout family, not the brand:

- Grocery thermal, restaurant, fast food, pharmacy, convenience, or Israeli
  supermarket.
- Paper width-to-height ratio.
- Header alignment and capitalization.
- Whether item rows use one price column or quantity/unit/price columns.
- Where tax, payment, footer, and barcode sit.

## 2. Choose one family

Pick the family with the clearest repeated structure and enough examples. Do not
blend two families into one preset. A grocery receipt with a restaurant tip line
will look synthetic.

Write a one-paragraph "layout spec" before coding:

```text
Family: US grocery thermal
Paper: narrow roll, roughly 1:2.4, warm off-white, monospaced
Header: centered store name, address, phone
Transaction: date left / time right, store/register/trans lines
Items: name left, row total right, multiplier line below indented
Totals: SUBTOTAL, TAX 8.25%, TOTAL
Payment: CASH or card brand, amount
Footer: THANK YOU! / PLEASE COME AGAIN, barcode
Photo: wood table, slight curl, uneven light, contact shadow
```

## 3. Measure the reference

Record proportions relative to paper width, not raw pixels:

| Measurement | Example | ReceiptGen equivalent |
| --- | --- | --- |
| Paper width | 1.0 | `LayoutConfig.thermal()` width 360-420 |
| Side margin | 0.045 | `_margin = width * 0.045` |
| Header height | 0.12 | `height // 24` font size |
| Body text | 0.034 | `width // 28..32` |
| Item row pitch | 0.05 | `text_height + 2` |
| Barcode width | 0.72 | `barcode_width=300` |

Also note:

- Ink color and density.
- Whether the paper is glossy, matte, faded, or creased.
- Perspective: flat scan, slight tilt, or phone photo.
- Background: wood, fabric, desk, tile, paper, or plain white.

## 4. Implement the preset

### 4.1 Add the enum and section order

`src/receiptgen/layout.py`:

```python
class LayoutPreset(StrEnum):
    LEGACY = "legacy"
    CLASSIC = "classic"
    THERMAL = "thermal"
    PHARMACY = "pharmacy"  # new


PHARMACY_SECTIONS: Final[tuple[Section, ...]] = (
    Section.STORE,
    Section.DETAILS,
    Section.DATE,
    Section.RECEIPT_ID,
    Section.SEPARATOR,
    Section.ITEMS,
    Section.SUMMARY,
    Section.PAYMENT,
    Section.FOOTER,
    Section.BARCODE,
)
```

Add ranges to `_PRESET_DEFAULTS` and a factory:

```python
@classmethod
def pharmacy(cls) -> Self:
    """Return the pharmacy template only."""
    return cls(preset=LayoutPreset.PHARMACY)
```

Keep `RANDOM_PRESETS = (LayoutPreset.LEGACY, LayoutPreset.CLASSIC)`. New
templates must be opt-in so existing seeds do not change.

### 4.2 Add a resource pack

```bash
mkdir -p src/receiptgen/resources/english/{fonts,products,stores}
```

- `products/names.txt`: one synthetic product per line.
- `stores/names.txt`: one synthetic store per line.
- `fonts/*.ttf`: a redistributable font. Check the license before committing.
  The English pack uses `cour.ttf`; the barcode helper looks for that filename.

Resource loading is automatic through `Catalog.load(language)` and
`FontBook.load(language)`. Use `language="english"`, `faker_locale="en_US"`,
and `direction="ltr"` for US layouts.

### 4.3 Add content rules

`src/receiptgen/content.py` already branches on `preset`:

```python
thermal = preset is LayoutPreset.THERMAL
phone = random_us_phone(rng) if thermal else random_telephone(rng)
date = random_us_date(rng) if thermal else random_date(rng)
```

For a new family, add only the fields that differ:

- Date/time format.
- Phone format.
- Item pricing style (weighed, multi-unit, restaurant modifiers).
- Payment labels.
- Tax rate default.

Do not change the RNG call order for existing presets. Add a new branch after
the existing draws so old seeds keep the same content.

### 4.4 Add renderer branches

`src/receiptgen/renderer.py` dispatches sections. Use one property and small
branches rather than a second renderer:

```python
@property
def _pharmacy(self) -> bool:
    """Whether the pharmacy template is active."""
    return self._layout.preset is LayoutPreset.PHARMACY
```

Then branch in `_draw_store`, `_draw_details`, `_draw_date`, `_draw_items`,
`_draw_summary`, and any new section. Reuse existing helpers:

- `Canvas.text_at(text, x=..., font_size=...)` for left-aligned rows.
- `Canvas.text_right(text, font_size=..., pad=...)` for prices.
- `Canvas.rule(font_size=..., pad=...)` for dashed rules.
- `Canvas.fit_font_size(text, preferred, max_width=...)` for long headers.

The thermal implementation is the reference:

- `_margin` and `_content_width` keep the print inside the paper.
- `_draw_thermal_items` puts the multiplier line under the item.
- `_draw_amount_row` aligns labels and dollar amounts.
- `_draw_payment` and `_draw_footer` use the new sections.

### 4.5 Wire the CLI

`src/receiptgen/cli.py` maps layout names to configs and chooses language
defaults:

```python
layout = {
    "random": LayoutConfig(),
    "classic": LayoutConfig.classic(),
    "legacy": LayoutConfig.legacy(),
    "thermal": LayoutConfig.thermal(),
    "pharmacy": LayoutConfig.pharmacy(),
}[args.layout]

thermal = args.layout == "thermal"
config = ReceiptConfig(
    layout=layout,
    language="english" if thermal else "hebrew",
    faker_locale="en_US" if thermal else "he_IL",
    direction="ltr" if thermal else "rtl",
    ...
)
```

If the new family needs different item counts or tax, set them here or in the
preset factory, not in the renderer.

## 5. Make it look photographed

The photo pass lives in `src/receiptgen/photo.py` and
`src/receiptgen/backgrounds.py`. It is enabled automatically for the thermal
preset and disabled for the Israeli presets unless explicitly configured.

Pipeline order:

```
render -> thermal fade -> colorize -> creases -> specks -> bend
       -> perspective -> rotate -> background + shadow -> lighting
       -> grain/blur -> JPEG
```

Tune `PhotoConfig`:

| Field | Effect | Starting point |
| --- | --- | --- |
| `scale` | Render resolution before bending | `1.45` |
| `margin` | Background around the paper | `0.15` |
| `bend` | Cylindrical curl and corner lift | `0.65` |
| `shadow` | Contact + ambient shadow strength | `0.62` |
| `lighting` | Directional light and vignette | `0.26` |
| `fade` | Thermal banding and blotches | `0.24` |
| `grain` | Sensor grain | `1.8` |
| `blur` | Camera blur | `0.55` |
| `jpeg_quality` | Final compression | `86` |

Use `background="wood"`, `"fabric"`, `"desk"`, `"tile"`, `"paper"`, or
`"auto"`.

### Adding a surface

In `backgrounds.py`:

1. Add a member to `BackgroundKind`.
2. Add it to `_SURFACES` with a sensible frequency.
3. Implement `_<surface>(size, rng) -> Image.Image`.
4. Add a `case` in `make_background`.

Keep textures procedural and seeded. Avoid bundling photographs; they bloat the
package and raise licensing questions.

### Photo-realism rules

- Warm the paper; pure white looks like a scan.
- Bend the page before compositing; do not rotate a flat rectangle.
- Use a contact shadow plus a softer cast shadow.
- Keep a highlight and a vignette; flat light looks synthetic.
- Add folds and specks, but keep text readable.
- Skip scanner noise and separate rotation when `photo=True`; the photo pass
  already includes those artifacts.

## 6. Render and compare

Generate a comparison set:

```bash
cd receiptgen
uv run python - <<'PY'
from pathlib import Path

from receiptgen import LayoutConfig, NoiseConfig, PhotoConfig, ReceiptConfig
from receiptgen import ReceiptGenerator, RotationConfig

out = Path("/tmp/layout-check")
out.mkdir(exist_ok=True)
common = dict(
    layout=LayoutConfig.thermal(),
    language="english",
    faker_locale="en_US",
    direction="ltr",
    max_product_name_length=26,
    min_items=4,
    max_items=12,
    vat_rate=0.0825,
    noise=NoiseConfig(enabled=False),
    rotation=RotationConfig(enabled=False),
)
config = ReceiptConfig(**common, photo=PhotoConfig(background="auto"))
for seed in range(8):
    receipt = ReceiptGenerator(config, seed=seed).generate()
    receipt.image.save(out / f"photo-{seed}.png")
    print(seed, receipt.image.size, receipt.data.store)
PY
```

Inspect at 100% and at thumbnail size. Check:

- Is the header readable and not clipped?
- Do prices align on the right margin?
- Does the tax rate match the totals?
- Is the paper edge believable?
- Does the background read as a surface, not a texture swatch?
- Are the shadows and highlights consistent?
- Does the barcode stay inside the paper?

If a render looks wrong, compare the flat version (`photo=PhotoConfig(enabled=False)`)
with the photo version. Fix layout bugs in the renderer, not with photo blur.

## 7. Add tests

At minimum:

- Preset geometry and section order.
- Content fields (date, phone, tax, payment labels).
- Item count and pricing styles.
- Totals equal the sum of rows plus tax.
- Existing random presets still exclude the new one.
- Photo defaults (on for the new family, off for old ones).
- Determinism for a fixed seed.
- Flat margins and barcode placement.
- CLI flags and JSON sidecar values.

Use the existing modules as templates:

- `tests/test_thermal.py`
- `tests/test_photo.py`
- `tests/test_layout.py`
- `tests/test_cli.py`

## 8. Document

- Add the preset to the README comparison table and CLI reference.
- Add a representative image and JSON sidecar under `docs/examples/`.
- Mention the dataset and license in `agents/AGENTS.md` if you used one.
- Update this skill if the workflow changed.

## Worked example: the thermal preset

What was added:

1. `LayoutPreset.THERMAL`, `THERMAL_SECTIONS`, and `LayoutConfig.thermal()`.
2. `resources/english/` with `cour.ttf`, US products, and US stores.
3. US date/phone helpers and thermal item pricing in `content.py`.
4. Thermal branches in `renderer.py` for centered header, contact block,
   date/time row, item rows, tax rate, payment, footer, and barcode.
5. `Canvas.text_at`, `text_right`, `rule`, `fit_font_size(max_width=...)`,
   `pad_top`, and `pad_bottom`.
6. `PhotoConfig` and the camera pass in `photo.py`, with procedural surfaces in
   `backgrounds.py`.
7. CLI `--layout thermal`, `--photo/--no-photo`, and `--background`.
8. Tests and `docs/examples/thermal.jpg` + `thermal.json`.

The key constraint: `RANDOM_PRESETS` stayed `(LEGACY, CLASSIC)`, so existing
seeds and datasets did not change.

## Pitfalls

- **Changing shared RNG draws.** Adding a random call before an existing branch
  changes every old seed. Add new draws after the old path or guard them.
- **Using RTL fonts for LTR text.** Use the English pack and `direction="ltr"`.
- **Copying real merchant data.** Use synthetic catalogues. Do not reproduce
  logos, loyalty numbers, or real addresses.
- **Trusting dataset totals.** Gemini labels are noisy. Recompute totals from
  items in tests.
- **Stacking noise and photo effects.** The generator already skips scanner
  noise and rotation for photo scenes.
- **Over-blurring.** If the text is unreadable at 100%, reduce `blur`, `bend`,
  or `fade` before adding more effects.
- **Bundling photos.** Keep backgrounds procedural and seeded.

## Definition of done

- The new preset is opt-in and documented.
- Existing seeded output is unchanged.
- Tests cover layout, content, rendering, photo behavior, and CLI.
- Ruff and pytest pass.
- A contact sheet of at least 8 seeds has been inspected.
- `docs/examples/` has a representative image and sidecar.
