# Indonesian closed bill

This opt-in preset follows the crêperie photograph supplied for review.
The examples use fictional store names, handles, staff, dates, and
transaction values. The preset supports English LTR and Hebrew RTL in the
same Indonesian rupiah market.

## Receipt structure

The section order is fixed. The store block contains a broad name, the
crêperie descriptor, a two-line Jakarta address, phone, and fictional social
handle. It is followed by a check number, guest/operator/POS fields, receipt
ID, and transaction date and time. Compact item rows lead into a subtotal,
emphasized grand total, cash tender, positive change, a closed bill timestamp,
and a thank-you footer. Tax is fixed at zero and omitted from print. IDR
amounts use comma-separated whole rupiah.

## Variation

| Component | Default and choices | Variation | Dependency and reason |
| --- | --- | --- | --- |
| Section order and hierarchy | Fixed | Fixed | Retains the closed-bill progression and three print scales. |
| Merchant | Three fictional names, equally likely | Broad | Store index also selects its paired street and social handle. |
| Address and phone | Three Jakarta streets/areas, house number 1–98, local-style phone | Broad | Derived from the identity stream. |
| Social handle | One fictional `.example` handle per merchant | Fixed per merchant | Keeps the store identity internally consistent. |
| Check and receipt IDs | Check 1,000–9,999, receipt ID `A` plus 12 digits | Broad | Transaction stream, independent of the basket size. |
| Guest and operator fields | Guests 1–4, five fictional operator names, cashier title | Broad | Transaction stream, independent of identity and basket. |
| Item count | Defaults to 5 and accepts any positive range | Broad | The basket stream samples up to 12 distinct products and allows repeats for larger orders. |
| Product and quantity | 12 translated products, quantity 1 or 2 with 1 weighted 3:1 | Broad | Basket stream. Item codes use a per-row stream. |
| Unit prices | 12,000–93,000 IDR in 3,000 IDR steps | Broad | Prices come from the basket stream and are multiplied by quantity. |
| Tax | 0% | Fixed | The zero value is in metadata and omitted from print. |
| Cash and change | Tender rounds up to the next 50,000 IDR. Change is tender minus total. | Derived | Guarantees cash reconciliation and positive change. |
| Date and time | Orders start from 10:00 to 22:59 local time and close 8–34 minutes later | Broad | Clock stream, independent of basket and identity. |
| Typography and paper | Bundled narrow thermal faces, 620 px default width, flat render | Fixed | Makes the wide total, narrow rows, and broad header reproducible. |
| Camera | Opt-in light-wood tabletop with frame aspect 0.61, scale 1.5, margin 0.068, bend 0.15, shadow 0.30, lighting 0.07, fade 0.10, grain 0.7, blur 0.30, JPEG quality 92 | Subtle | Reuses the seeded camera pass and frames the paper closely. An explicit photo seed changes the capture while retaining the transaction. |

The receipt seed derives separate identity, basket, transaction, clock, and
per-row code streams. Merchant, guest, operator, check, receipt, and timestamp
choices stay fixed when changing the item count at the same seed. The cash
figures follow the basket totals.

The reference's date/time beside the receipt ID represents transaction start.
The footer's closed-bill timestamp is later by 8–34 minutes. The image remains
flat by default. If the camera pass is enabled, it uses the existing bundled
light-wood surface.
