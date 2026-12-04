# Fuel receipt reference

The source is test row 20 (zero-based) of
[`pontusnorman123/wildreceipt`](https://huggingface.co/datasets/pontusnorman123/wildreceipt)
at revision `d3422895fe0494bcad4beb512fb2feb47f463c59`. `original.jpg` preserves
the extracted image bytes. The dataset card declares no license; the reference
is retained only as local review evidence.

The seed-22 flat English candidate was approved on December 4, 2026. The
[comparison](approved-comparison.png) and [matching JSON](fuel-english-flat.json)
record the sample at a 372 px paper width.

## Measured layout

| Property | Value |
| --- | --- |
| Character cell | 0.0334 paper widths |
| Line pitch | 0.0693 paper widths |
| Left text margin | 0.195 paper widths |
| Price column | right edge four cells from the trim |
| Section gaps | 3.1 pitches before pump, 1.93 before tax, 1.9 before card, 1.85 before loyalty |
| Stroke weight | 3 px at 398 px paper |

The reference crop loses part of the left and bottom paper edges. The mockup
omits the unreadable partial line rather than inventing content.
