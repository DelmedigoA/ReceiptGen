# Split-by-seat restaurant check

The reference is [train row 50](https://huggingface.co/datasets/docjay131/receipts-ocr-dataset/viewer/default/train?row=50)
of `docjay131/receipts-ocr-dataset` at revision
`ffb6088ef715689558289378fd26259f02f9910e`. The draft retains the centered
merchant block, paired table details, per-seat taxes, wide `Balance Due` row,
and asterisk lines that reach nearly to the price column.

| Component | Default and variation | Dependency |
| --- | --- | --- |
| Paper and lettering | 500 px wide with a fixed section hierarchy and 38 px print inset. Rules use a 16 px face at the example width. The body uses bundled TillCheckMono in English and Heebo Medium in Hebrew. | Sizes scale with width. The optional body font can be supplied independently. |
| Merchant and server | One of three fictional restaurant identities and one of three server names, each chosen uniformly. | The merchant stream also controls the address and phone. Server and table details use the transaction stream. |
| Seating and basket | Five to eight item rows by default. Two, three, or four seats are sampled with weights 8, 3, and 1, capped by the item count. Rows are shared as evenly as possible. Nine menu entries are chosen uniformly per row. | Seat and item counts have independent streams. Entrées offer a one-dollar cheese modifier with probability one in three, drawn independently for each row. |
| Transaction | Tables 1–30, seatings 1–2, receipt numbers 10000–99999, all uniform. The timestamp comes from its own stream within the 730 days starting January 1, 2025, at 11:00–21:59. | Currency is USD in both languages. Tax is rounded per seat at 7% by default. The combined balance sums the seat totals. Suggested tips of 18%, 20%, and 22% use the pre-tax subtotal. |

The fixed comparison uses seed 50 and five items. Match the paper width at the
seat dividers when comparing the flat print against the reference.
