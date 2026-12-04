---
name: code-drawn-logos
description: Draw or explore small, original logos and marks with Pillow or existing vector tools when the user wants editable, deterministic shapes instead of generated artwork.
---

# Code-drawn logos

Use this skill for small logo marks, receipt emblems, stamps, and icon concepts
that can be built from simple geometry. Follow the project's existing drawing
tools and asset formats. In a Pillow-based project, draw shapes directly and
keep the script reproducible. Use an image-generation workflow when the user
wants painterly detail, texture, or other artwork that is difficult to express
as geometry.

## Make useful marks

- Start with the subject, where the mark will appear, and its final printed or
  displayed size. Keep the silhouette recognizable at that size.
- Make requested concepts meaningfully different in overall silhouette and
  composition. Vary the idea itself, such as a circular cut fruit, a diagonal
  bunch of roots, and a compact tree-like vegetable, instead of only changing
  small details.
- Build with a small number of filled forms. Use negative space for important
  separations and interior cuts. Keep stroke and gap widths large enough to
  survive resizing and narrow receipt printing.
- Supersample raster marks before reducing them to their target size. Inspect
  the final marks at both native size and the intended print size. Check for
  tangencies, accidental gaps, thin details, and collisions with nearby text.
- Use original, fictional symbols. Do not trace or imitate a real merchant's
  distinctive logo. A supplied mark can be edited when the user has authority
  to use it.
- Keep the mark separate from wordmark text so the caller can resize, align, or
  replace either part independently.

## Show concepts

When a user asks for several directions, place them on one neutral sheet with
consistent size and contrast. Add short labels outside the marks so the user
can tell the concepts apart. Render and inspect the sheet before sharing it.
If the project will use one mark, keep the drawing code in a small helper or
asset script that produces the final image in the project's expected format.

## Example

The example script draws three black produce marks with Pillow geometry and
exports an antialiased white-background sheet. Run it from the repository root
with `uv run python agents/skills/code-drawn-logos/scripts/draw_produce_marks.py`.
Pass `--output /path/to/file.png` to choose another destination.

![Three Pillow-drawn produce logo concepts: citrus, carrots, and broccoli](assets/produce-mark-examples.png)

See [the example script](scripts/draw_produce_marks.py) for the complete drawing
code.
