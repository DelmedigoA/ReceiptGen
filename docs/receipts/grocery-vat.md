# Grocery VAT invoice

## Reference

The layout follows `train` row 108 of the MIT-licensed
[`docjay131/receipts-ocr-dataset`](https://huggingface.co/datasets/docjay131/receipts-ocr-dataset)
at revision
[`ffb6088ef715689558289378fd26259f02f9910e`](https://huggingface.co/datasets/docjay131/receipts-ocr-dataset/tree/ffb6088ef715689558289378fd26259f02f9910e).
The downloaded JPEG has SHA-256
`fd80c99fe61d125d8e58a7d7d27af5a64e4061d1de7ba4674d74c9eaa4065b4a`.
The source is a grocery VAT invoice with pack-size and price columns, a
separately indented weight calculation, and a multi-rate VAT table.

The implementation prints the same structure with fictional merchant,
product, and transaction values. The merchant, product names, and numeric
identifiers are synthetic. The currency is ZAR and VAT is
price-inclusive. The standard rate defaults to 15 percent. Zero-rated goods
use code `*`, and standard-rated goods use code `A`.

## Variation

| Component | Default and choices | Variation level | Reason |
| --- | --- | --- | --- |
| Paper width | 398 px | Fixed | Matches the source's narrow grocery thermal proportions. |
| Merchant | Four fictional grocery names, sampled uniformly | Broad | Store identity is replaceable while the receipt family stays recognizable. |
| Address | Four fictional street and area pairs, randomized house number | Broad | Each store prints local-style contact details. |
| Item count | Configured inclusive range, default 10–14 | Broad | Basket length should change naturally. |
| Basket | 24 fictional bilingual products, sampled without replacement until the pool is exhausted | Broad | Names, packs, tax groups, and prices vary independently of layout. |
| Tax code | Food staples use `*` and selected packaged goods and bags use `A` | Fixed by item | Each product keeps a coherent zero or standard rate. |
| Quantity | One pack 72% of the time, otherwise 2–4 packs uniformly. Weighted produce ranges from 0.250 to 1.750 kg. | Broad | The source mixes pack-priced and weight-priced lines. |
| Weighted price | Product-specific seeded range in cents per kg | Broad | The extended line total is rounded to the nearest cent with half-up rounding. |
| VAT rate | 0 percent and configurable standard rate, default 15 percent | Fixed by item class, configurable rate | Both groups remain represented in the invoice table even when a short basket has no lines for one group. |
| Register fields | Seeded slip, till, cashier, date, and time | Broad | Transaction identifiers are incidental details. |
| Print columns and invoice order | Store, details, items, summary, payment, footer | Fixed | These define the referenced grocery invoice. |

Merchant, address, date/time, identifier, basket, tender, and per-item pricing
use separate seed-derived random streams.

The flat English and Hebrew replay commands use seed 13 and 14 items:

```sh
uv run receiptgen --layout grocery-vat --language english --seed 13 --items 14 --no-photo --no-noise --no-rotation --json -o english.png
uv run receiptgen --layout grocery-vat --language hebrew --seed 13 --items 14 --no-photo --no-noise --no-rotation --json -o hebrew.png
```

The comparison candidate is still an implementation draft. The source
comparison and matched crops remain in the temporary review directory until a
specific generated receipt is approved for retention.

The supplied Willow Pantry mockup guides the large wordmark, top margin, compact item rows, indented extended weight line, and two-row register block. Seed 13 uses Willow Pantry and a fresh 14-item basket.
