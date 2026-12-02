# Fast-food review examples

The McDonald's-style fast-food preset pairs a fictional storefront and order
with the recognizable pickup number, paper printing, and camera treatment.
The examples below began with the user's local flat reference,
`notebooks/hi.png`, and their choice to review and iterate together. The
light-wood tabletop is the only bundled surface; keep it fixed to this family.
Other receipt families render flat by default.

## Reviewing the middle bend

Render the baseline and a bend-only variant at one seed and item count.
Compare crops that cover the bend and span both paper edges. Align the paper
at an unaffected landmark, such as the pickup-number rule. Keep the tabletop,
edge artwork, camera angle, and lighting controls steady. Add a few full
renders with other seeds to show the range from barely bent to strongly bent
and from raised to recessed. The user asked for the middle bend to vary
freely, including its position and direction. Its bounds still protect the
readability of the order.

In the first round, seed 22 with eight items made the paper noticeably
flatter under the pickup number while retaining the same order. The crops
matched paper width at 30% of the sheet height, above both bends. Small
full-page previews marked the crop locations. The two drafts were generated
with these flags.

```sh
uv run receiptgen --layout fast-food --seed 22 --items 8 --no-noise \
  --no-fast-food-variation --json --out /tmp/receipt-bend-baseline.png
uv run receiptgen --layout fast-food --seed 22 --items 8 --no-noise \
  --vary-fast-food bend --json --out /tmp/receipt-bend-varied.png
```

Ask a concrete follow-up when the crops are visible. For example, “The bend
moves through the middle of the receipt. Should the pickup-number block and
the spacing around it stay fixed as the bend varies?”

## Recording the variation decisions

| Component | Treatment | Choices or constraints |
| --- | --- | --- |
| Pickup number and totals | Fixed structure | Fields, hierarchy, and arithmetic stay legible. Their values come from each order. |
| Pickup gap | Subtle | Varies by ±0.8% of paper width below the divider. Number size and horizontal centering stay fixed. |
| Item and price columns | Subtle | The item column shifts by up to ±1.2% of paper width; row alignment stays consistent within each receipt. |
| Camera roll | Subtle | 82% of angles use a triangular distribution within ±2.5°; 18% are sampled uniformly within ±11°. |
| Tabletop | Subtle | Reframe the same light-wood surface with a 1.10–1.42× crop. |
| Shadows | Subtle | Bias direction toward the reference. Vary softness and strength within bounded ranges. |
| Middle bend | Broad | Ridge position ranges from 1–99% of paper height, with either flex direction and independently sampled slope. 20% of receipts have almost no bend (0–0.07); the rest range from 0.13–0.72 strength. |
| Edge legend | Broad | None 15%, left 20%, right 45%, both 20%. Each printed side samples wording and ink. |
| Reverse print | Broad | Vary mirrored copy and placement; keep show-through faint with a 0.88–1.00 opacity multiplier. The QR artwork appears 80% of the time. |
| Paper length | Broad | Fit to the order. The wider default range is 2–14 items. Explicit item bounds take priority. |
| Typeface | Broad | Choose equally from Share Tech Mono, Till Check Mono, Till Mono, and IBM Plex Mono. The comparison sheet remains subject to user approval. |

These are the trial's current settings. Record any user-approved revisions
with the exact comparison and settings after each review round.
