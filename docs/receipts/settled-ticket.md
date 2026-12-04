# Settled ticket reference

The reference is row 208 (zero based) of the `train` split of
[docjay131/receipts-ocr-dataset](https://huggingface.co/datasets/docjay131/receipts-ocr-dataset),
revision `ffb6088ef715689558289378fd26259f02f9910e`. The renderer uses
fictional merchant and transaction information.

The design retains the centered merchant block, bold server and station row,
order and customer details, dashed separators, prominent settled heading,
right-aligned prices, cash and change, and ticket and timestamps at the foot.
The first layout review is based on flat print. The reference includes paper
curvature, a shadow, and uneven lighting. The examples are draft candidates
for visual review, and the reference photograph is kept outside the repository.

| Component | Default and variation | Dependency |
| --- | --- | --- |
| Print | Fixed section order on 420 px paper, using TillCheckMono in English and Heebo Medium in Hebrew. The server and station are emphasized. | Width and body font can be overridden. |
| Merchant and order | Fictional merchant, address, and phone, with independently seeded basket, identities, clock, and transaction fields. Two items by default. | Item count can be fixed or given as a range. The existing language-specific catalogues supply the menu. |
| Settlement | Station and guest count are each drawn from 1–4 and the ticket number from 1–99. Closing follows order creation by 8–34 minutes plus 0–59 seconds. | Tax is computed on the basket at 9.5% by default. Cash tender rounds up to the next whole 5 currency units. |
| Capture | Flat by default, with explicit camera capture on the bundled light-wood tabletop. The camera uses scale 1.42, margin 0.12, bend 0.26, shadow 0.48, lighting 0.20, fade 0.16, grain 1.2, blur 0.40, JPEG quality 89. | Camera randomness is derived from the receipt seed or an explicit photo seed. |
