# English produce-heavy grocery receipt

## Intent

`produce` is an opt-in US grocery preset for testing receipt extraction on baskets with fresh fruit and vegetables sold by weight and by the unit. It generates a fictional market receipt with narrow paper, compact item rows, and a cash checkout. The existing random sampler continues to choose `legacy` and `classic`.

## Reference and approach

The reference is [train row 190](https://huggingface.co/datasets/docjay131/receipts-ocr-dataset/viewer/default/train?row=190#row-viewer) of `docjay131/receipts-ocr-dataset`, revision `ffb6088ef715689558289378fd26259f02f9910e`. The dataset card identifies the license as MIT. The cached JPEG is 688 × 1024 and has SHA-256 `ccfa2d70de2e66514fe63e20f939ed7379557d42bfbdb31e3b58336743cb3839`.

The photo shows warm paper on wood with a horizontal fold. The paper is about 420–440 px wide across the printed area. Item names start about 3–4% of the local paper width from the left edge, item amounts end around 83%, and totals and tender end around 93%. The item pitch is about 4–5% of paper width. The centered header includes the merchant, contact details, and hours. A gap leads into the item list, with no column headings or rule. The closeout prints subtotal, total, cash, change, item count, a timestamp and transaction identifiers, then a centered shopping footer. The reference has sparse unit-multiplier details. The frequent weight rows in `produce` are a deliberate change.

The chosen design uses the existing semantic transaction builder and a small produce renderer built on `Canvas`. Merchant profiles keep contact fields and prices together, and the validator reconciles every printed amount. A thermal renderer variant would share more drawing code but would couple different spacing and section order. A separate transaction builder would duplicate pricing and validation. Rewards and discounts would require new printed fields and arithmetic, and the existing `thermal` preset already covers general grocery.

## Receipt and variation

| Component | Treatment | Default, bounds, and dependencies |
| --- | --- | --- |
| Merchant | Broad | Choose uniformly among `orchard-lane-market`, `willow-street-grocer`, and `cedar-row-market`. Each fictional profile binds its name, location, contact details, opening hours, register, and product prices. `--profile` pins a market. The header pairs an original produce-crate emblem with the market name in heavy capitals. The address ends with a city, state and ZIP line. |
| Paper and typography | Subtle | Sample 380–420 px uniformly for the paper width. Use the bundled Share Tech Mono face (SIL Open Font License) at 1.08 times the layout text size and 0.83 horizontal scale. A Python `FontBook` override controls the face. Fit paper height to the printed rows and add top and bottom padding of 15% and 5.5% of the width in the default section order. |
| Sections | Fixed by default | Centered name, address, contact and hours, then basket, subtotal and total, cash and change, count and transaction identifiers, and a short centered footer. Labels start at 4.2% of the width, item amounts end at 84%, and totals end at 94%. Use a 4.3%-of-width main row pitch and smaller indented quantity lines. TOTAL and CASH use heavier lettering. |
| Basket | Broad | Choose 12–18 lines uniformly by default. `--items` accepts a count or inclusive range. For three or more lines, sample an integer produce quota from `ceil(0.60 × lines)` through `floor(0.80 × lines)`, inclusive. Use one produce line for one- and two-line orders. |
| Pricing | Broad | Choose the weighed quota uniformly from a strict majority through all produce lines. Each profile supplies 16 weighed produce, eight unit produce, and ten unit staples. Pick distinct products until their pool is exhausted, then allow repeats. Weights are uniform from 0.35–3.00 lb in 0.01 lb increments. Unit quantities of one, two, or three have weights of 4:1:1. Compute each line in cents with half-up rounding and print the same quantity and unit price used in the calculation. |
| Checkout | Fixed rules, broad values | The fictional profiles use zero tax for their grocery baskets. Cash is rounded up to the next $5 denomination, with exact cash on multiples of $5. Count each weighed row as one scan and each unit-priced quantity as its scanned pieces. Sample the checkout time within printed business hours. A separate stream keyed by the transaction barcode selects one of five fictional cashier names with equal probability. Print the surname and given name beside ITEMS. |
| Capture | Explicit camera | `--photo` frames the receipt almost edge-to-edge vertically on dark horizontal boards. The paper has a small tilt, a contact shadow, and a fold crossing the middle of the basket. The CLI retains its normal scan and rotation behavior. Pass `--no-photo --no-noise --no-rotation` for a flat render. |

Use separate seeded streams for profile, basket count, product selection, quantities, transaction identity, and font. At a fixed seed, font and capture changes preserve the transaction data. The produce profile engine runs by default in both Python and the CLI. Merchant profiles supply the category and pricing data required by produce. Pre-existing presets retain their own default and semantic paths. The sidecar identifies pounds and produce-specific checkout data, and pre-existing sidecars keep their schema.

## Checkout wording

Shelf labels use the product first and qualify it with variety, preparation, size, or pack count. Examples include `A-AVOCADO HASS EACH`, `PASTA SHELLS 16 OZ`, and `RICE BROWN LONG GRAIN 1 LB`. The catalog supplies the complete printed name for each store. The R- and A- prefixes mirror the abbreviated style visible in the source. Pounds print as `1.23LB @ 2.59/LB`, produce sold by the piece as `3EA @ 1.59/EA`, and repeated packaged staples as `2 @ 5.59`. The item count, cashier, timestamp, register identifiers, and three-line shopping footer follow the cash closeout.

## Verification and review

Verify the CLI and Python defaults, the full default basket range, small explicit counts, row arithmetic, cash/change, item count, flat rendering at the minimum width, and a deterministic photo. Compare existing presets against the base revision with identical seeds and settings. Run the repository format, lint, and test checks.

The PR carries a flat PNG, a camera JPEG, both JSON sidecars and a reference comparison. The independent review packet includes a full reference/candidate pair, paper-width-matched views of the header, item rows, totals, and glyphs, and a contact sheet of eight seeds. Keep the draft comparison and its replay snapshot outside the approved imitation archive pending a visual decision.
