# Singapore tea-bar queue ticket

## Reference and design

The layout follows `cindyliang/receipts-v1`, train row 3 (zero-based), at
revision [`fd1a856f4573281a365cd315ec05bb79eba60228`](https://huggingface.co/datasets/cindyliang/receipts-v1).
The source is a photographed CHAGEE tea-bar queue ticket with a centered oval
mark, a branch and address block, a large queue number, a two-column POS
metadata grid, a quantity and amount table with indented modifiers, GST totals,
and a card payment row.

The implementation uses the fictional merchant Moss Leaf Tea Bar and an
original code-drawn leaf roundel. It does not copy the reference brand, logo,
menu, or transaction. The flat candidate was approved before implementation;
the [reference and approved comparison](../../assets/imitations/tea-bar/)
preserve the visual study.

English is the default and prints Singapore GST at 9%. Hebrew is an explicit
RTL variant that prints Israeli VAT at 18%. Both variants keep the same section
order and transaction rules. The 530 px paper is flat only; the camera pass is
not available for this family.

## Receipt structure

The section order is fixed: store, order number, details, items, summary,
payment, and footer. The header contains the original roundel, merchant name,
two or three address lines, and the tax registration number. The queue number
is the largest printed line, with the order type underneath. The metadata grid
places receipt number, shift, PAX, and cashier on the reading-start side and
terminal, date, and timestamp on the reading-end side. Item rows print quantity,
name, and amount, with zero to two `**` modifier rows per drink. Totals run
Sub Total, Transaction discount in parentheses, Sub total Aft Disc, GST, and
Grand Total. The payment row follows a blank line, then a two-line thank-you
footer.

The queue number and receipt number are independent. The discount applies to
the subtotal, GST applies to the discounted subtotal, and the payment always
equals the grand total.

## Variation settings

| Component | Default and choices | Variation | Dependency and reason |
| --- | --- | --- | --- |
| Paper and sections | 530 px wide, flat, fixed section order | Fixed | Preserves the narrow queue-ticket silhouette and the approved reading order. |
| Typeface | TillCheckMono Regular in English, Heebo Medium in Hebrew | Fixed per language | Keeps the narrow thermal face and supports Hebrew shaping. `--font` overrides the body face. |
| Merchant and mark | Moss Leaf Tea Bar with an original leaf roundel | Fixed | Fictional identity and an original mark avoid copying the reference brand. |
| Address | Five Singapore or four Israeli whole-address options | Subtle | The identity stream chooses the whole block, including whether it prints two or three lines. |
| Queue number | Three digits, 001–999 | Broad | Transaction stream, independent of the receipt number. |
| Receipt number | Generated identifier | Broad | Transaction stream. |
| Order type | English `Take Away`/`Dine In`; Hebrew `לקחת`/`במקום` | Subtle | Transaction stream. `Take Away` is twice as likely. |
| Shift and PAX | Shift 1–3, PAX 1–4 | Subtle | Register and transaction streams. |
| Terminal | Five Singapore branch codes or three Tel Aviv branch codes | Broad | Identity stream. |
| Item count | 1–5 drinks | Broad | Basket stream. `--items` accepts a fixed count or inclusive range. |
| Menu | 12 localized tea drinks, priced in local cents | Broad | Basket stream. The first items are distinct; larger orders sample with replacement. |
| Quantity | One or two servings | Subtle | 80% one, 20% two. The line total is quantity times unit price. |
| Modifiers | Sugar level and ice level | Broad | Each item independently receives 0–2 modifiers, each with 85% probability. |
| Discount | 5% usual, 10% occasional | Subtle | 80/20 choice, applied before GST and printed in parentheses. |
| Payment | Master Card, VISA, NETS, or cash; Hebrew localized | Broad | Transaction stream. The printed amount always equals the grand total. |
| Footer | Three localized two-line thank-you variants | Subtle | Footer stream. The footer block stays fixed while its wording changes. |

Each independently configurable component uses its own seed-derived stream:
identity, basket, transaction, date, register, discount, and footer. Changing
the item count at a fixed seed therefore keeps the merchant, queue number,
receipt number, timestamp, discount rate, and footer stable. Per-item codes use
the basket stream.

## Replay

The English and Hebrew examples use seed 22 and one item:

```sh
uv run receiptgen --layout tea-bar --language english --seed 22 --items 1 --no-photo --no-noise --no-rotation --json -o english.png
uv run receiptgen --layout tea-bar --language hebrew --seed 22 --items 1 --no-photo --no-noise --no-rotation --json -o hebrew.png
```

The [mixed-seed sheet](../../assets/imitations/tea-bar/mixed-seeds.png) renders
seeds 30–37 in both languages with `--items 1-5` and the same flat flags.
