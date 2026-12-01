# Fast-food paper surface

The fast-food `bend` variation wraps the receipt around a sampled paper
surface instead of displacing a flat image with hand-painted highlights.
Geometry, shading, and the tabletop shadow come from the same height field.

## What changed

- **Cross-section:** a flat contact zone in the middle with both edges rolling
  up at independently sampled angles. The roll weakens toward one end so the
  paper silhouette bends instead of only narrowing.
- **Fold:** a dihedral hinge with two nearly flat panels and a narrow
  transition. A positive strength lifts the panel below the crease, a negative
  strength lifts the panel above it. The panel that touches the table keeps its
  cut edge fixed, so text above the hinge is not sheared.
- **Placement:** folds inside 18-34% of the paper height move to 17% or 35%,
  which keeps them off the pickup-number band and away from the cut edges that
  produced the old necking artifact.
- **Shading:** one sampled key light per receipt. Normals come from the surface
  slopes, the crease gets a thin fiber line and a highlight on the lit side,
  and the camera-light gradient uses the same azimuth.
- **Shadows:** the compositor splits the height map into contact, mid, and
  lifted bands and offsets each band along the light. A flat receipt keeps a
  tight contact shadow; a lifted panel casts a wider, softer one.
- **Pose:** the camera keystone still uses `PhotoConfig.bend`, which is shared
  by every fast-food receipt. The paper curl now uses only the sampled bend, so
  a sampled near-flat receipt is actually near flat.

## Parameters

Sampled from `random.Random(f"{seed}:bend")` unless noted.

| Parameter | Default or bounds | Notes |
| --- | --- | --- |
| Fold position | 17-84% of paper height | Sampled 1-99%, then `_crease_position` moves it out of 18-34%. |
| Fold strength | ±(0.05-1.45) | Sign picks which panel lifts. |
| Fold slope | ±0.16 | Plus a quadratic curve in ±0.05. |
| Crease dihedral | 4-18° | Derived from fold strength. |
| Crease width | 1.0-2.8% of paper height | `tanh` transition; reads as a line, not a hill. |
| Overall curl | 0-27° per edge | Scaled by sampled bend, then by 0.8-1.25 per edge. |
| Flat contact zone | 18-42% of paper width | Fraction that stays on the table. |
| End taper | ±0.45 | How much weaker the curl is at one end. |
| Longitudinal bow | ±1.2° | Low-amplitude bow along the length. |
| Key light | azimuth -160° to -110°, elevation 34-58° | `random.Random(f"{seed}:light")`; shared by shading and shadows. |

## Compatibility

- `variations=()` and every non-fast-food layout keep the previous code path
  byte-for-byte.
- Other fast-food variations (`background`, `angle`, `shadow`, `length`,
  `edge`, `reverse`, `columns`, `pickup-spacing`) are unchanged.
- The `bend` variation output changes. That is the point of the variation.
- New draws use dedicated streams, so order data and other components keep
  their previous values.

## Reproduce the comparison

```sh
# Before (0877bdd)
git checkout 0877bdd
uv run receiptgen --layout fast-food --seed 55 --items 8 --no-noise \
  --no-rotation --vary-fast-food bend --json --out /tmp/bend-before.png

# After
uv run receiptgen --layout fast-food --seed 55 --items 8 --no-noise \
  --no-rotation --vary-fast-food bend --json --out /tmp/bend-after.png
```

![Before and after for four seeds](before-after.jpg)

![Crease and edge details](crease-detail.jpg)

## Not in this change

- The renderer does not yet pass pickup-number, barcode, or totals bounds into
  the photo pass, so fold placement uses a fixed safe band rather than measured
  content. A measured version can replace `_crease_position` later.
- The painted bottom-right dog-ear in `fast_food_art.py` is still independent
  of the geometric fold; the two can pick different corners.
- No paper-thickness rim, cut-edge waviness, or Jacobian-based antialiasing.
