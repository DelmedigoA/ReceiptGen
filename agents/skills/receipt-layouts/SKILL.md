---
name: receipt-layouts
description: Propose, implement, and review synthetic ReceiptGen families from receipt references. Select a Hugging Face dataset receipt for new proposals without a supplied reference, then use it for layout matching, seeded variation, and exact replay.
---

# Receipt Layouts

Read the repository's [agent instructions](../../../AGENTS.md) and the
[layout implementation map](../../AGENTS.md).

## Select a reference

Use this step even for a proposal with no implementation. If the user supplies
a specific reference, inspect that image first. Otherwise, browse
[`docjay131/receipts-ocr-dataset`](https://huggingface.co/datasets/docjay131/receipts-ocr-dataset)
on Hugging Face using the [dataset access and contact-sheet instructions](../../AGENTS.md#access).
Inspect a labeled sample across the `train` split, then open promising receipts
at full size. Pick one legible receipt that shows the defining sections and
adds a layout pattern the existing presets do not cover. Use the photo to
confirm the structure and the OCR text to find candidates.

Show or link the selected receipt in the proposal. Record the dataset ID,
split, zero-based row, and revision or immutable URL when available. Explain
which visible features motivate the layout, which details may vary, and how
the preset would use fictional merchant and transaction data. If no suitable
row is available, explain the gap and ask for a reference.

Keep the exact reference image bytes for comparison. For a supplied image,
record its origin or path and permission to retain it.

Start with the [receipt imitation review skill](../receipt-imitation-review/SKILL.md)
and ask how the user wants to review the result before changing the renderer.

## Measure and render

1. Inspect the picture at thumbnail size and 100%. Record the paper corners
   and local paper widths at named landmarks where perspective changes scale.
   Mark edges that leave the camera frame as cropped. Measure margins,
   section starts and gaps, line pitch, glyph size and weight, column
   alignment and indents in units of paper width. Note which details are
   printed and which come from the paper, camera, or lighting. Use the image
   to resolve conflicts with OCR labels.
2. Describe the section order and content rules before editing the generator.
   Give a new family an opt-in preset. Use fictional names, logos, and
   transaction details. Check subtotal and tax against the synthetic items.
   Implement and verify the family in every supported language as described
   below.
3. Generate the flat layout first with `--no-photo --no-noise --no-rotation`.
   Check that real content can fit each column and that the footer stays on
   the page for both short and long orders. Toggle decorations independently
   if the family supports it. Add back print, folds, shadows, lighting, and
   compression after the layout aligns, but only for the fast-food family. Every
   other family stays flat with scanner noise and rotation. Reuse the bundled
   light-wood tabletop; do not add a new surface. Keep camera and separate
   rotation from compounding. For fast-food, the default scanner noise applies
   to the receipt inside the camera pass.
4. Keep a single comparison seed and fixed settings while adjusting one
   detail at a time. Show the original beside every candidate. Resize both
   using one uniform scale per image so the measured paper widths match.
   For a local review, measure width at that height, crop matching landmarks,
   and give both crops the same paper width and magnification. Use padding to
   align panels and label each. Preserve the source images separately from
   the composite. If perspectives differ, report what height you measured.
   For typography, use an additional crop of the same kinds of glyphs.
   Compare cap height, character pitch, stroke weight, and numeral shapes.
   If evaluating a new typeface, keep the seed, content, and camera settings
   fixed and record the font file and its redistribution license.
5. Generate fresh unseeded orders and a contact sheet across at least eight
   seeds. Check required sections, realistic variation, totals, and margins.
   At one fixed seed, change just one feature at a time. Compare the full
   structured order for appearance-only changes. Exercise both ends of any
   count range. Verify that `RANDOM_PRESETS` stays limited to legacy and classic
   and run the repository's format, lint, and test checks.

## Specify component variation

Describe the reference as components future layouts can reuse. Include paper
geometry, print zones, reverse print, decorations, camera pose, and lighting
when present. The surface is fixed to the bundled light-wood tabletop and is
only used by the fast-food family. Do not propose another tabletop or scene
props. Mark
each component fixed, subtly varied, or broadly varied. Record what stays
recognizable, which choices are common, which are rare, and which combinations
require other components. For example, keep the
pickup number and totals readable, give camera rolls a bias toward upright,
and let edge text vary in placement, wording, and ink.

Use a separately derived seed for each independently configurable component
so its choices are repeatable and can be checked in isolation. Use the PR
template to record defaults, ranges or options, weights, constraints, and
verification evidence for every new or revised imitation.
For typography, compare matched glyph crops at the same paper width, record
the font files and redistribution licenses, and use equal odds only among
fonts the user approves for that receipt family. Keep explicit overrides.

## Support every language

Implement each new layout family in every language ReceiptGen supports
(currently English and Hebrew). Make each language selectable through the
CLI and Python API. Use localized labels, catalogues, and fonts, and mirror
the reading order where needed for RTL. Check bidirectional alignment in
rows that mix Hebrew with prices, identifiers, or punctuation. Keep the
family's transaction rules when changing the print language unless the
request also changes the market.

## Include examples with each PR

Commit at least one synthetic example image and its matching JSON sidecar per
language for each new preset. Link the pairs from the README and the preset's
PR. Give the exact CLI commands and seeds so a reviewer can regenerate them.
If a preset has distinct transaction forms, show the forms that change the
printed structure. Include the reference comparison and mixed-seed sheet in
the review material. Keep draft reference images and replay bundles outside
the repository until the visual approval step below.

## Capture and verify a replay

Keep the unapproved comparison in a review directory outside the repository's
`assets/imitations/`. Put draft replay inputs in a separate temporary directory.
Record the exact CLI flags, including the seed and extension. Sidecar metadata
omits generator inputs. Defaults can change between revisions, so a recipe
includes the actual renderer source and resource bytes as well as the flags.

For a JPEG or PNG from the CLI, use the replay helper from the repo root. Supply
all generation options after `--`, apart from the seed, output path, and batch
count. Below, `$review` and `$inputs` are separate paths and `$inputs` does not
yet exist.

```sh
uv run --locked receiptgen --layout fast-food --seed 22 --json -o "$review/fast-food.jpg"
uv run --locked python agents/skills/receipt-layouts/scripts/replay.py capture \
  --inputs "$inputs" --candidate "$review/fast-food.jpg" \
  --reference "$review/original.jpg" --seed 22 -- --layout fast-food
uv run --locked python agents/skills/receipt-layouts/scripts/replay.py verify \
  --inputs "$inputs" --candidate "$review/fast-food.jpg" --reference "$review/original.jpg"
```

The helper snapshots `src/` (including fonts, catalogues, and art),
`pyproject.toml`, and `uv.lock`. It records exact file hashes, the Python and
imaging library versions, the OS and architecture, and the uv version. The
Git ID is context for the snapshot, which also captures uncommitted code.
Verification uses the archived source and a fresh locked virtual environment
in a separate process. Use the uv version and platform recorded in the recipe.
It checks decoded pixels and complete receipt JSON. Confirm the archive,
reference, lockfile, and each asset have SHA-256 digests. When changing the
helper, verify that a one-byte change to a copy of the archive fails before
the renderer runs.
If generation uses a public Python entry point or external font, catalog, or
tabletop, capture a runnable command and the external inputs with their hashes
in the snapshot and apply the same clean-process comparison. Record any
additional environment inputs that the command depends on. For preset photo
settings, capture explicit overrides as supplied. Populating every field of
`PhotoConfig` can replace the preset's own defaults.

## Save only after visual approval

Ask the user to approve a *specific* original-and-candidate comparison. Include
matched detail crops when seeking feedback on a local change. Treat instructions
to implement the workflow and approval of a particular render as separate steps.

After approval, verify the exact candidate again and save its untouched original,
render, matching JSON sidecar, `recipe.json`, and `source.tar.gz` together under
`assets/imitations/<family>/`. Keep the generated filename so the sidecar still
points to it. Include reference provenance and the approved comparison ID or
filename. Retain the previous approved set until its replacement has passed
verification. Include a recipe and source archive whenever sharing the approved
set so a later renderer revision can evolve independently.

## Fast-food example and transfer trial

The fast-food reference is train row 20 (zero-based) of
`docjay131/receipts-ocr-dataset`, cached at `/tmp/receipts-ocr/all/020.jpg`.
Recover the row using the [dataset instructions](../../AGENTS.md#access) if
needed. The seed-22 candidate uses the bundled Share Tech Mono font and the
bundled light-wood tabletop, the only supported surface, and is reproducible
with the command above. The
pickup number and indented combo modifiers are structural. Use
`--fast-food-font`, `--stickers`, `--edge-print`, and `--items` to
exercise independent options. For count, use an integer or an inclusive range.

For a fresh-agent trial, provide an isolated repository copy, this skill, and
one new reference. Provide no earlier imitation chats. Ask for a draft
comparison, its verified replay inputs, and several seeded orders. Record
where the agent had to guess or find information outside the handoff. Revise
this skill and rerun affected steps if needed. The visual approval gate
applies to the trial.

See the [independent restaurant trial](references/transfer-trial.md) for the
changes made after the first handoff.
