# ReceiptGen project and agent guide

This is the canonical guide for contributors and agents. The root
[`AGENTS.md`](../AGENTS.md) points here. Reusable skill guidance and its
references live in `agents/skills/`; tool-specific agent profiles stay in the
directories required by Codex (`.codex/agents/`) and OpenCode
(`.opencode/agents/`) and point back to this guide.

## Current product scope

- The current release generates English receipts as flat document images.
- The basic Python SDK path disables scanner noise with
  `NoiseConfig(enabled=False)`, and rotation and perspective are off unless
  enabled explicitly. Paper wrinkles remain enabled by default.
- Keep document-level noise, degradation, rotation, and perspective available
  as explicit options.
- "Flat" means the receipt is shown by itself without a photographed scene. It
  does not mean removing printing that belongs on the paper: preserve details
  such as mirrored back-print or vertical edge legends.
- The catalog can optionally show the one approved light-wood tabletop behind
  any layout. Paper wrinkles apply whether the tabletop is on or off.
- Keep photo-style composition confined to the optional approved tabletop.
  Do not add other backgrounds or general camera controls. Future versions may
  add broader language and photo features.

## Development

- Use `uv` for every Python command: `uv run pytest`, `uv run ruff check .`,
  and `uv run ruff format --check .`.
- Use Python 3.11+ and follow Ruff's configured formatting, typing, and
  docstring rules.
- Do not add dependencies, change packaging, or make unrelated public API
  changes without an explicit request.
- Seed all randomness. A fixed receipt seed must reproduce the same layout,
  content, and image. Give independently variable features derived random
  streams so one option does not shift another feature's choices.
- Keep printed quantities, prices, discounts, tax, and totals consistent.
  Use fictional merchants and products; do not copy protected merchant marks
  or unique identifiers.

## Adding or revising a receipt layout

Use the [receipt-layouts skill](skills/receipt-layouts/SKILL.md). It combines
reference selection, visual review, variation design, implementation, and
replay guidance. Keep a new family separate from existing layouts and use the
shared generation interface and layout registry.

When changing catalog data, use the
[receipt-datasets skill](skills/receipt-datasets/SKILL.md). For small original
marks, use the [code-drawn-logos skill](skills/code-drawn-logos/SKILL.md).

For a layout PR, include its reference provenance, replay inputs, synthetic
example image and matching JSON. Record component defaults, choices or bounds,
weights, dependencies, and the reason for each variation level. Preserve
relevant local work and stage only files that belong to the requested change.

## Documentation and assets

- `agents/` is the canonical home for agent instructions, skills, and their
  references. Keep skill links relative and update every reference when a path
  changes.
- Keep `README.md` and user-facing product documentation in their normal
  locations.
- Keep generated outputs, dependency caches, and temporary review material out
  of source control unless the task specifically requires an approved example.
- Keep future extension notes brief. Do not add inactive compatibility layers
  or placeholder code for capabilities that are out of scope.

## Verification

For code changes, run and report:

1. `uv run ruff format --check .`
2. `uv run ruff check .`
3. `uv run pytest`

Also run the repository's configured type checker when one exists. If formatting
fails, format the changed files and rerun the check.
