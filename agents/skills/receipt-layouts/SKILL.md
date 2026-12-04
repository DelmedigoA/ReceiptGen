---
name: receipt-layouts
description: Select, build, or review a mockup-based ReceiptGen layout with measured structure, controlled variation, reproducible output, and review evidence.
---

# Receipt Layouts

Use this skill when proposing, adding, or revising a receipt family. Read the
[project and agent guide](../../AGENTS.md) first.

The current runtime supports English receipt documents. Keep the basic SDK
output free of noise, rotation, and perspective unless requested. Paper
wrinkles are on by default. The catalog can optionally show the one approved
light-wood tabletop, including its fixed photo-style paper treatment. Broader
language and photo integrations are future work; do not implement them as part
of layout changes unless asked.

Flat output shows the receipt by itself by default. Preserve printed paper
details such as mirrored back-print and vertical edge legends; these are part
of the layout, not environmental composition. The catalog can optionally show
the one approved light-wood tabletop behind any layout. Paper wrinkles apply
whether that background is on or off. Keep photo composition confined to this
optional surface; do not add other backgrounds or general camera controls.

## Choose and record a reference

- Inspect a user-supplied reference first. If none is supplied, select one
  readable receipt from the project's
  [receipt OCR dataset](https://huggingface.co/datasets/docjay131/receipts-ocr-dataset)
  using the access guidance in [receipt-datasets](../receipt-datasets/SKILL.md).
- Choose a receipt whose printed structure adds a useful layout pattern. Record
  its source, immutable revision or URL, split, and row when applicable. Retain
  only assets that are allowed for the project and record their provenance.
- Inspect the pixels at thumbnail size and full size. Use OCR as a search aid;
  trust the printed image when text and pixels disagree.
- Describe section order, margins, line pitch, columns, typography, transaction
  fields, and the paper's width-to-height ratio. Separate printed details from
  any environment visible in the reference.
- Use fictional merchants, products, and transaction details. Do not copy a
  merchant's distinctive logo or unique identifiers.
- Before visual iteration, establish whether the user wants to review each
  round or wants a complete draft for later review. Follow a choice already
  given in the request.

## Build a flat baseline

1. Check the current branch and working tree. Preserve existing work and keep
   unrelated files out of the change.
2. Define the content rules and section order before editing the renderer. Add
   the family through the shared generation interface and layout registry.
   Keep the printed transaction internally consistent.
3. Render a flat receipt with fixed content and seed. Keep noise and geometry
   effects disabled while aligning the baseline. Compare it side by side with
   the reference; check section order, wording, type size, margins, row spacing,
   columns, and footer.
4. Make a matched-crop sheet for the header, item rows, totals, and representative
   glyphs. Match paper width and magnification. Use the same seed and content
   while changing one visual detail at a time. See the
   [produce crop example](references/produce-matched-crops.png).
5. Check short and long baskets, clipping, overlaps, and arithmetic. Keep the
   final image paired with its matching JSON.

## Specify variation and keep it reproducible

Describe each independently configurable component as fixed, subtly varied,
or broadly varied. For every component, record its default, choices or bounds,
weights, dependencies, and why that variation level fits the reference.

Give independently configurable components separate seed-derived random
streams. At one fixed seed, change one component at a time and confirm that
unrelated values remain stable. Then render a mixed batch of at least eight
seeds. Check that the defining receipt structure remains recognizable and that
totals remain valid.

## Examples, replay, and verification

- Register each supported layout once; the catalog and generation interface
  must use that registry.
- Add tests for the layout, content rules, seeded replay, and relevant CLI or
  SDK behavior. Verify each retained layout over multiple seeds.
- Include an English synthetic example image and matching JSON for each new
  layout. Link both from user documentation and describe the exact seed and
  options needed to regenerate them.
- Keep comparison images, replay inputs, and approval status with the relevant
  family. Do not label a draft as approved.
- Run `uv run ruff format --check .`, `uv run ruff check .`, and
  `uv run pytest`. Run any configured type checker as well.

For reproducibility, preserve the exact reference, seed, generation options,
and source revision used for a comparison. If a replay bundle is needed, use
the repository's replay helper under `scripts/` and confirm it against the
current code before documenting its command.

## Handoff

A new contributor should be able to find the reference, explain the layout's
fixed and variable parts, regenerate the documented example, and see which
tests cover its behavior. Update this skill when the workflow itself changes;
keep layout-specific results in that layout's review material.
