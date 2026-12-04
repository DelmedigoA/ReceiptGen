---
name: receipt-imitation-review
description: Guide user review of a new or revised ReceiptGen imitation. Ask how the user wants to iterate, show matched crops, and record which receipt components stay fixed or vary before visual approval.
---

# Receipt imitation review

Use this skill when creating or revising a receipt imitation. Read the
[receipt-layouts skill](../receipt-layouts/SKILL.md) for reference selection,
measurement, rendering, and exact replay.

## Ask first

Before editing the renderer, ask whether the user wants to review and iterate
together until they approve a specific render, or wants the agent to prepare
a draft independently for review. If they already chose, use their choice.
Inspect the source and collect baseline evidence while waiting.

## Review and iterate

1. Show the selected reference with a full candidate. Ask the user which parts
   should stay fixed, vary subtly, or vary broadly. Record their decisions
   in the review notes. Mark undecided details as open.
2. Study the printed wording as carefully as the shapes. Record capitalization,
   abbreviations, word order, item qualifiers, pack sizes, unit notation,
   punctuation, cashier and transaction lines, and where quantity details
   appear. Use the image to check OCR because extracted text can omit rows or
   misread them. For a fictional receipt, use fictional merchants and products
   while following the source's wording patterns. Never copy a merchant's name,
   logo, or unique product branding unless the user supplied or authorized it.
   Keep printed quantities and prices consistent with the generated transaction.
   For a new mark built from simple shapes, use the
   [code-drawn logos skill](../code-drawn-logos/SKILL.md).
3. Make the first candidate flat and replayable. Hold one seed, item count,
   transaction, and typeface while aligning the section order, margins, row
   pitch, price columns, whitespace, and footer. Keep the matching JSON beside
   the image so wording edits can be checked against the data.
4. Compare the complete reference and candidate, then make one labeled sheet
   with matched crops of the header, item rows, totals, and representative
   glyphs. Scale each crop to the same local paper width, report the landmark
   used when perspective changes that width, and include enough surrounding
   content to show context. Use the full view to judge paper length, margins,
   and section spacing. Inspect the sheet both at thumbnail size and full
   resolution. A useful worked example is shown below.
5. When a user asks for a closer match in broad terms, translate that into
   visible adjustments tied to the reference. Check product description style,
   header lettering and mark, detail-line wording, alignment and spacing,
   totals hierarchy, and footer wording. Keep each iteration focused. Change
   one related group at a time, regenerate the same seed and transaction, and
   compare again. This makes it clear whether a visual change helped.
6. Once the flat print is legible and aligned, add the camera treatment only
   for the fast-food family. Every other family stays flat. Match the paper's
   share of the frame, tilt, perspective, shadows, lighting, folds, and print
   fade. The surface is fixed to the bundled light-wood tabletop; do not add a
   different tabletop or scene props. Tune the camera while retaining the same
   transaction. Check the paper edges and footer after the effects, and confirm
   a repeated seed gives the same photo.
7. After the single-seed comparison, render a mixed batch of at least eight
   seeds. Check that the desired source features stay recognizable across
   varying baskets, receipt lengths, and merchant profiles. For fast-food, keep
   the example receipt's flat and photographed versions paired with their
   matching JSON.
8. Share each meaningful revision with the user. Say what changed and ask
   about the next visual decision. Apply their feedback, regenerate the
   comparison, and repeat until they approve a specific candidate. If the
   user chose an independent draft, resolve routine choices and present one
   review packet with the major assumptions and the candidate.
9. Record decisions in the receipt PR, including the degree, bounds, frequency,
   and dependencies of each variation. Capture the approved candidate's
   replay inputs using the implementation skill. Include the full comparison,
   matched crops, batch sheet, exact commands, reference provenance, and
   settings in the PR or linked review material. Link a synthetic image and
   matching JSON for each supported language in the PR. Keep draft and approved
   outputs distinct throughout the review.

### Worked comparison

This matched-crop sheet shows a source and a fictional produce receipt at the
same local paper width. It compares the header, shelf wording and detail rows,
totals, and subtotal/total glyphs. Preserve this view as review evidence when
updating the receipt; use it as a guide to crop selection and labeling. The
iteration kept the seed-22 transaction fixed while the merchant mark, product
descriptions, quantity notation, spacing, and totals typography were refined.
The camera version was tuned after the flat sheet, then both print modes were
checked across eight seeds.

![Reference and fictional produce receipt with matched header, item, totals, and glyph crops](references/produce-matched-crops.png)

Read the [produce matched-crop example](references/produce-matched-crops.png)
for a full worked comparison and the
[fast-food examples](references/fast-food.md) for crop framing and examples of
fixed, subtle, and broad variation.
