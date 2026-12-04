# Singapore tea-bar queue ticket

This approved flat draft follows a photographed Singapore tea-bar receipt from
`cindyliang/receipts-v1`, `train` split, zero-based row 3, at revision
`fd1a856f4573281a365cd315ec05bb79eba60228`. The merchant, branch address, menu,
and transaction details in the candidate are fictional. The reference is
retained with permission as supplied for review.

The approved mockup is `approved-mockup.png` with matching
`approved-mockup.json`. The original side-by-side comparison is
`approved-comparison.png`; matched detail crops are in `matched-crops.png`.
The source photograph is `reference.jpg`.

## Components

- Centered original leaf roundel, branch name, two or three address lines, and
  a tax registration number. The mark is an original drawing, not the reference
  brand, and uses one fixed shape per render.
- Large centered `Queue No:` line with the order type underneath. The queue
  number is the visual anchor and is independent of the receipt number.
- Two-column POS metadata: receipt number, shift, PAX, and cashier on the left;
  terminal, date, and timestamp on the right.
- Quantity, item name, and amount table, with `**` modifier rows indented below
  each drink.
- Sub Total, percentage transaction discount in parentheses, subtotal after
  discount, GST, and Grand Total, followed by the payment row and a two-line
  thank-you footer.
- Flat print only. The camera pass is not available for this family.

The example arithmetic is internally consistent: the discount applies to the
subtotal, GST applies to the discounted subtotal, and the payment equals the
grand total.

## Variation settings

| Component | Default and choices | Variation | Dependency and reason |
| --- | --- | --- | --- |
| Paper and section order | 530 px wide, flat, with store, queue, metadata, items, totals, payment, and footer sections | Fixed | Keeps the narrow queue-ticket silhouette and the approved reading order. |
| Logo mark | Original leaf roundel | Fixed | One approved original mark preserves brand recognition without copying the source. |
| Address and wording | Singapore addresses, two or three lines | Subtle | The identity stream chooses a whole address block, including its line count. |
| Queue number | Three digits, 001–999 | Broad | Transaction stream. Printed separately from the receipt number. |
| Order type | `Take Away` twice as likely as `Dine In` | Subtle | Transaction stream. The printed wording changes but the layout does not. |
| Metadata | Shift 1–3, PAX 1–4, terminal code, receipt number, timestamp | Subtle | Register, identity, and transaction streams keep the fields independent. |
| Item count | 1–5 drinks, default range | Broad | Basket stream. `--items` accepts a fixed count or inclusive range. |
| Menu and modifiers | 12 localized tea drinks; sugar and ice modifiers | Broad | Basket stream. Each item independently receives 0–2 modifiers. |
| Quantities | One or two servings | Subtle | 80% one, 20% two. The line total is quantity times unit price. |
| Discount | 5% usual, 10% occasional | Subtle | 80/20 choice. Applied before GST and printed in parentheses. |
| Payment | Master Card, VISA, NETS, or cash | Broad | Transaction stream. The payment amount always equals the grand total. |
| Footer | Three localized two-line thank-you variants | Subtle | Footer stream. Wording changes without moving the footer block. |
| Typeface | TillCheckMono Regular in English, Heebo Medium in Hebrew | Fixed per language | Keeps the narrow thermal face and supports Hebrew shaping. `--font` overrides the body face. |

## Replay

The committed examples use seed 22 and one item:

```sh
uv run --locked receiptgen --layout tea-bar --language english --seed 22 \
  --items 1 --no-photo --no-noise --no-rotation --json -o english.png
uv run --locked receiptgen --layout tea-bar --language hebrew --seed 22 \
  --items 1 --no-photo --no-noise --no-rotation --json -o hebrew.png
```

The mixed-seed review sheet uses the same flags with seeds 30–37.
