# Restaurant check reference

The source is train row 6 (zero-based) of the MIT-licensed
[Receipts OCR dataset](https://huggingface.co/datasets/docjay131/receipts-ocr-dataset).
`original.jpg` preserves the extracted source image.

The reference informs the English restaurant-check layout and its compact
itemized order, unpaid balance, and pre-tax gratuity suggestions.

The receipt uses the bundled Till Check Mono font, an unslashed-zero derivative
of Till Mono v2.1.1 distributed under the SIL Open Font License. The flat
renderer and seeded content share the common ReceiptGen generation interface.
