# Proposal: randomize the fast-food order stamps

Status: finalized as a pull request · Branch: `feat/fast-food-stamp-randomization`

## What we mean by "stamps"

The fast-food preset already prints two overlapping die-cut paper labels on the
header: a cream tag with a fictional red/gold burger emblem, each with a contact
shadow and slight rotation. `tests/test_fast_food.py` detects them as red pixels
(`r - g > 90 and g < 80`), so the test calls them *stamps*. In this document
"stamp" means that physical order-seal label, not an ink stamp.

## Current behavior

| Aspect | Today |
| --- | --- |
| Presence | `FastFoodConfig.stickers` is `True` by default, so both stamps always print. `"auto"` samples on/off per seed. |
| Count | Always exactly 2. |
| Position | Fixed: `(0.47w, -0.12w)` and `(0.52w, 0.04w)` in `fast_food_art._sticker` call site. |
| Rotation | `uniform(-13, -8)` and `uniform(-17, -10)` degrees. |
| Size | `0.18 * paper width`, tag aspect `1 : 1.18`. |
| Artwork | One emblem: red disc, gold bun/patty, red sesame dots. Label stock is cream. |
| Layering | Painted after the header, after edge print and fold; before the camera pass. |
| Variation | Not an entry in `FastFoodVariation`, so `--vary-fast-food` cannot change it. Only on/off. |
| Seed | Shared `random.Random(seed)` for angles; `np.random.default_rng(seed)` for grain. |

Relevant code: `src/receiptgen/fast_food_art.py:258-292` (`_sticker`),
`:395-411` (call site), `src/receiptgen/config.py:120-128`,
`src/receiptgen/generator.py:183`.

## Goal

Make the stamps a first-class, independently seeded component so a fresh order
looks like a different shift printed it, without losing the recognizable
red-and-gold order-seal look or covering the pickup number.

Keep the current output byte-identical when the new variation is off. Defaults
must reproduce today's two fixed stamps because existing seeds are contractual.

### Before and after

Same seed, same order: the fixed pair on the left, the stamped variation on the
right.

![Before and after](stamps/before-after.png)

## Visual options to pick from

The implemented sampler lives on this branch
(`src/receiptgen/fast_food_art.py`, `scripts/stamp_review.py`). All panels use
seed 22, seven items, Share Tech Mono, and no photo/noise/rotation so only the
stamps change. The baseline is the current fixed pair.

### Current look vs. natural variation

![Overview](stamps/overview.png)

Twelve natural seeds, full receipts:

![Natural batch](stamps/natural-batch.png)

### Count

Pick the count mix. The prototype weights are 1 = 30%, 2 = 55%, 3 = 12%,
4 = 3%.

![Counts](stamps/counts.png)

### Emblem family

Pick which fictional marks are allowed. Prototype weights: burger 60%,
chicken 15%, fries 15%, drink 10%.

![Emblems](stamps/emblems.png)

### Palette

Pick the allowed colour families. Prototype weights: red/gold 70%,
brick/navy 15%, green/gold 15%.

![Palettes](stamps/palettes.png)

### Label stock and edge

Pick the stock textures and whether perforated die-cuts appear. Prototype
weights: cream 75%, warm white 15%, kraft 10%; perforated 20%; wear 0–12%.

![Stocks](stamps/stocks.png)

### What to answer

| Decision | Options in the sheets | Prototype default |
| --- | --- | --- |
| Count mix | 1, 2, 3, 4 | 30 / 55 / 12 / 3 |
| Emblems | burger, chicken, fries, drink | 60 / 15 / 15 / 10 |
| Palette | red-gold, brick-navy, green-gold | 70 / 15 / 15 |
| Stock | cream, warm white, kraft | 75 / 15 / 10 |
| Edge | plain, perforated | 80 / 20 |
| Wear | none to 12% | uniform 0–12% |

Marks on any sheet are enough: "two stamps dominant, burger and fries only,
red-gold and brick-navy, cream only, plain edges" is a complete answer.

## Proposed design

### 1. New variation token: `"stamps"`

Add `"stamps"` to `FastFoodVariation` and `FAST_FOOD_VARIATIONS` so
`--vary-fast-food stamps` works without new CLI plumbing. The prototype leaves
it out of `DEFAULT_FAST_FOOD_VARIATIONS`, so it stays opt-in and existing seeds
keep their exact output until this review approves the look.

Add a separate `FastFoodConfig.stamps` field only if we need explicit playback:
`"auto"` (default, seed-sampled) or an integer count. Keep the existing
`stickers` boolean as the master on/off switch and CLI flag, so `--stickers
false` still means "no stamps" and old recipes keep working.

Seed streams, one per independently checkable component:

| Stream | Controls |
| --- | --- |
| `{seed}:stamps` | Count, anchor, scale, angle, emblem, stock |
| `{seed}:stamps:0`, `{seed}:stamps:1`, … | Per-stamp jitter (position, angle, size, grain) |
| `{seed}:stamp-ink` | Emblem palette and print wear |

### 2. Count and placement

Sample a count, then place each stamp from a set of anchor zones rather than
fixed coordinates.

| Count | Weight | Notes |
| --- | --- | --- |
| 1 | 30% | One seal, usually straddling the header's top-right corner. |
| 2 | 55% | Current look: overlapping pair. |
| 3 | 12% | Third seal lower-right or clipping the right edge. |
| 4 | 3% | Busy shift; still bounded to the header half. |

Anchors are expressed as fractions of paper width so scale stays consistent:
header top edge, top-right corner, right edge at header height, and just below
the header. Each stamp receives `±0.025w` position jitter. A stamp may leave the
paper on the top or right (camera crops it), but at least one stamp must keep
its full emblem visible.

Hard exclusion box: the pickup-number block, the `COUNTER COPY` banner text, and
the first two item rows. Placement rejects a candidate whose emblem bounds
intersect that box; this preserves legibility (a rule the reference doc already
treats as fixed).

### 3. Rotation and scale

- Angle: `uniform(-18, -3)` for the laid-down look; 10% get `uniform(2, 12)`
  (the opposite lean), 8% get `uniform(-2, 2)` (nearly straight).
- Scale: `0.15–0.21 × paper width`, biased to `0.18`; the third and fourth
  stamps draw 8% smaller so clusters read as separate labels.
- Keep the tag aspect and corner radius proportional to size.

### 4. Artwork families

The reference's defining cue is a cream die-cut label carrying a round red
emblem with gold food shapes. Preserve that; vary the interchangeable parts.

| Component | Treatment | Choices |
| --- | --- | --- |
| Label stock | Subtle | Cream, warm white, pale kraft. Same die-cut edge and shadow recipe. |
| Emblem shape | Moderate | Burger (60%), chicken drumstick (15%), fries carton (15%), drink cup (10%). All fictional, drawn with the existing primitive style. |
| Palette | Subtle | Red/gold 70%; brick/navy 15%; green/gold 15%. Never reuse a real chain's mark. |
| Edge treatment | Subtle | Plain die-cut 80%; perforated edge 20% (dashed outline inset by 2 px). |
| Wear | Subtle | 0–12% alpha erosion at label corners; keep the emblem readable. |

Do not add photographic sticker art or real logos. Everything stays vector-drawn
in `fast_food_art.py`, matching the existing `_burger_mark` approach.

### 5. Render order

Keep stamps above reverse print, edge legend, and the fold, and below the camera
pass, exactly as today. If two stamps overlap, the later one wins, so sort by
sampled angle so the more upright label sits on top. Reuse the existing shadow
and contact-shadow code; derive grain from the per-stamp stream.

## Backward compatibility

- `variations=()` (all tests and old recipes) must produce today's exact
  two-stamp render. Implement `"stamps"` as an early-return branch that calls
  the current fixed placement; do not re-derive it from new samplers.
- The red-pixel regression `stamps[: row // 8].sum() > 300` uses the default
  seed and `variations=()`, so it stays green by construction.
- `RANDOM_PRESETS` is unchanged; fast-food remains opt-in.
- No dependency or public API changes. `FastFoodConfig` gains at most one
  optional field.

## Tests and evidence

Implemented in `tests/test_fast_food.py`:

1. **Opt-in** — `stamps` is absent from `DEFAULT_FAST_FOOD_VARIATIONS`, and
   rendering with `variations=()` never calls the stamp sampler.
2. **Reproducible** — `variations=("stamps",)` gives identical bytes on repeat.
3. **Structure preserved** — enabling stamps leaves `receipt.data` and
   `receipt.layout` identical to the baseline for the same seed.
4. **Coverage rule** — across 400 seeds, every stamp stays above the
   pickup-number band and at least one is fully visible.
5. **Count range** — the same 400 seeds produce counts 1, 2, 3, and 4, never
   outside 1–4.
6. **Visual batch** — `scripts/stamp_review.py` writes the before/after,
   count, emblem, palette, stock, and 12-seed contact sheets.

Report the same checks as every PR: `ruff format --check`, `ruff check`,
`pytest`. The implementation passes `ruff` on changed files and the full
suite (143 tests). `ruff format --check .` still flags the pre-existing
`notebooks/something.ipynb`, which fails the same way on `main`.

## Risks

- **Naming collision.** `--stickers` already means on/off; adding a `stamps`
  variation with a different name could confuse users. Recommendation: keep the
  CLI flag, document "stamps" as the variation token, and say "order seals" in
  user-facing help.
- **Readability.** More than two seals can crowd the header. The exclusion box
  and a hard cap of 4 mitigate this.
- **Camera crop.** Stamps sampled off the top/right may lose most of the emblem
  after the photo pass. At least one fully visible stamp is required.
- **Trademark drift.** New emblems must stay generic; reuse a closed fictional
  shape library rather than adding real chain cues.

## Open decisions for the reviewer

1. **Count weights** — is 1/55/12/3 right, or should two stamps stay dominant at
   ~75% like the reference?
2. **Artwork breadth** — keep only burger variants, or allow drumstick/fries/
   drink emblems?
3. **Variation level** — should `"stamps"` be on by default for fast food, or
   opt-in like a new family would be?
4. **Naming** — `stamps` vs `seals` vs extending the existing `stickers` field
   with `"auto"`/count values.

## Suggested implementation order

1. Freeze the default render with a hash test.
2. Extract the fixed placement into a `_fixed_stamps()` helper.
3. Add the `"stamps"` variation and the sampler behind it.
4. Add emblem/palette variants.
5. Add the coverage assertion and the contact-sheet script.
6. Run verification and record matched crops + replay flags in the PR.

## Replay inputs for the comparison batch

```sh
uv run receiptgen --layout fast-food --seed 22 --no-photo --no-noise --no-rotation \
  --fast-food-font share-tech-mono --json --out /tmp/stamps-baseline.png
uv run receiptgen --layout fast-food --seed 22 --no-photo --no-noise --no-rotation \
  --fast-food-font share-tech-mono --vary-fast-food stamps --json --out /tmp/stamps-varied.png
```
