# French café note

## Reference and design

The layout follows `docjay131/receipts-ocr-dataset`, train row 62 (zero-based),
at revision [`ffb6088ef715689558289378fd26259f02f9910e`](https://huggingface.co/datasets/docjay131/receipts-ocr-dataset/viewer/default/train?row=62).
The source is a French café note with a large wordmark, a compact group of drink
rows, a prominent right-aligned total, a separate inclusive VAT breakdown, and
a short service and visit footer. The transaction uses fictional details for
Belle Rive in Lyon.

English and Hebrew renders keep the source's French euro formatting and 10%
inclusive tax calculation. Prices use a comma for the decimal separator and an
asterisk before printed amounts. Metadata records `subtotal` as the value before
included VAT, `vat` as the included tax amount, and `total` as the gross sum of
the printed item amounts. The three tax lines show the base, included VAT, and
gross total.

The item rows use the bundled TillCheckMono Regular font for English and Heebo
Medium for Hebrew. The original uses a script wordmark. This implementation
uses the already bundled David Libre Regular face for a large, lightly slanted
mixed-case wordmark, with a short hand-drawn swash. Hebrew reverses the slant
and swash. Body rows keep a narrow 22–25 px pitch at 504 px paper width. The
English and Hebrew layouts use separate language fonts and left-to-right and
right-to-left shaping respectively. `--font` overrides the body font. The
comparison and exact seed-62 renders are shown in the PR examples.

## Variation settings

| Component | Default and choices | Bounds or frequency | Dependencies and reason |
| --- | --- | --- | --- |
| Paper and sections | 504 px wide and 750 px starting height, with store, details, items, summary, and footer sections | Fixed by default | Preserves the narrow note and its section order. Rendered height follows item count and the printed content. |
| Typeface | David Libre Regular wordmark in both languages, with TillCheckMono Regular body in English and Heebo Medium body in Hebrew | Fixed by language, with `--font` override for body text | Keeps the merchant mark distinct and receipt rows narrow. |
| Merchant | Belle Rive, Lyon | Fixed | Synthetic merchant identity keeps the café family recognizable without copying the source brand. |
| Address | Lyon address, localized for Hebrew | Fixed | Maintains the French market setting. |
| Phone | Fictional French-format number | Three two-digit groups, each 10–99 | Transaction identity uses its own seeded random stream. |
| Register | `Caisse` or localized equivalent | 1–4, equal integer choices | Printed in the transaction details. |
| Note number | Five-digit receipt number | 10,000–99,999 | Seeded transaction identity. |
| Date and time | Day-month-year and 24-hour clock | Years 2019–2025, months 1–12, days 1–28, hours 08–21, minutes 00–59 | Seeded transaction details use day bounds valid in every month. |
| Item count | 3 items | `--items` accepts a positive integer or inclusive range | The compact reference has three rows. Longer orders retain the same row style and grow vertically. |
| Product selection | 9 beverage and pastry names, localized into English or Hebrew | The first 9 items are unique within an order. Additional rows sample from the menu with replacement. | Seeded basket stream allows varied fictional orders. |
| Quantity | Usually one serving | 90% one, 10% two | Quantity is drawn independently per row and controls the printed line total. |
| Menu price | EUR, tax included | Sparkling water €3.60–5.20, lemonade €3.90–5.60, apple juice €4.20–5.90, espresso €2.20–3.60, coffee with milk €3.10–4.50, black tea €2.80–4.10, hot chocolate €4.20–6.20, almond croissant €4.40–6.80, lemon tart €4.80–7.20. Prices advance in €0.10 steps. | Basket stream. A two-serving line multiplies the selected unit price by two. |
| VAT | 10% included in menu prices | Configurable with a 10% default | VAT is calculated as `gross × rate / (1 + rate)`, rounded half up to cents. |
| Service footer | Service included, net price, thank-you line | Fixed | Preserves the source's closing block. |

## Replay

The bilingual flat examples use seed 62 and three items. They can be regenerated
with:

```sh
uv run receiptgen --layout cafe-note --language english --seed 62 --items 3 --no-photo --no-noise --no-rotation --json -o english.png
uv run receiptgen --layout cafe-note --language hebrew --seed 62 --items 3 --no-photo --no-noise --no-rotation --json -o hebrew.png
```
