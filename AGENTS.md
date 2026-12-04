# ReceiptGen

Python package that renders synthetic Israeli supermarket receipts as images
(PNG, JPEG, PDF) with matching JSON metadata. Layout, content, and scanner noise
are randomized, but a seed always reproduces the same output.

Two Israeli layout presets are built in: `legacy` (date-first, dataset style)
and `classic` (store-first, fixed 448x888). An English/US grocery preset,
`thermal`, is opt-in. Receipts render flat by default with scanner noise and
rotation; only the fast-food presets use the bundled light-wood tabletop by
default. The default random sampler still chooses only `legacy` and `classic`,
so existing seeds are stable.

## Commands

| Task | Command |
| --- | --- |
| Sync dependencies | `uv sync` |
| Test | `uv run pytest` |
| Lint | `uv run ruff check .` |
| Format check | `uv run ruff format --check .` |
| Generate a receipt | `uv run receiptgen --help` |

Use `uv` for every Python command. Never run bare `python`, `pip`, `pytest`, or
`ruff`; they may use the wrong environment.

## Layout

- `src/receiptgen/` is the package. Entry point: `receiptgen.cli:main`.
  - `cli.py`, `config.py`, `layout.py`, `content.py`, `renderer.py`, `canvas.py`
  - `noise.py`, `rotation.py`, `photo.py`, `backgrounds.py`, `models.py`,
    `receipt.py`, `generator.py`, `catalog.py`
  - `identifiers.py`, `resources.py`, `barcode.py`
  - `resources/hebrew/` and `resources/english/` hold fonts and catalogues.
- `tests/` is the pytest suite, one module per area. The full suite runs in
  under 10 seconds.
- `agents/` holds dataset and layout-extension guidance for agents, plus the
  `receipt-layouts` skill. Use it when proposing or adding a new receipt family.
- `notebooks/` holds the original notebook and assets. Reference only; it is not
  packaged.
- `output/`, `dist/`, `.venv/`, and `augraphy_cache/` are generated or local.
  Do not edit them.

## Conventions

- Python 3.11+; development uses 3.15 from `.python-version`.
- Ruff: line length 100, target py311, Google docstrings, annotations required
  (`ANN`, `D`), double quotes.
- Pydantic models for validated settings and data; frozen models use
  `extra="forbid"`.
- Use `from __future__ import annotations` in new modules.
- Seed all randomness explicitly. A receipt seed must reproduce the same image,
  layout, and data. Noise seeds derive from the receipt seed unless overridden.
- Keep Hebrew RTL rendering intact. Pillow 3.15 wheels include Raqm on macOS;
  changing the Python version can break shaping. English thermal layouts use
  `language="english"`, `faker_locale="en_US"`, and `direction="ltr"`.
- New layout families are opt-in. Do not add them to `RANDOM_PRESETS` without a
  migration plan; existing seeds must stay byte-identical.
- The camera pass is available only for the English and Hebrew fast-food
  presets, where it is enabled by default. Every other preset always renders
  flat with scanner noise and rotation. The bundled light-wood tabletop is the
  only supported surface; do not add procedural backgrounds or scene props.
  When the fast-food photo pass runs, scanner noise is applied to the receipt
  inside it and separate rotation is skipped to avoid stacking artifacts.
- Augraphy is pinned to a git commit because the PyPI release crashes in
  Scribbles on modern NumPy. Do not bump it casually.
- Do not add dependencies, change packaging, or rewrite the public API without
  asking first.

## Receipt imitation and variation

For a new layout proposal, use the
[`receipt-layouts` reference selection workflow](agents/skills/receipt-layouts/SKILL.md#select-a-reference).
If the user has not supplied a reference, select and inspect a receipt from
the project's Hugging Face dataset before proposing the layout.
Implement each new family in every language supported by ReceiptGen. Include
an example image and matching JSON for each language in the preset's PR.

For every new or revised receipt imitation, start with
`agents/skills/receipt-imitation-review` and ask how the user wants to iterate.
Study the reference with the `agents/skills/receipt-layouts` skill. Identify its reusable components and
decide how often and how far each can change. Preserve structural details,
legibility, and transaction rules. Use small changes for features that define
the reference's look and broader choices for interchangeable details. Keep
unusual effects uncommon when the reference warrants it.

Do not introduce a new tabletop or background. The fast-food family keeps the
bundled light-wood surface; every other family stays flat. The camera pass is
not available outside fast-food.

Give independently configurable components their own seed-derived random
streams. Verify a fixed seed with one component changed at a time, then review
a mixed batch. In each receipt PR, record each component's default, choices
or bounds, probability or weights, dependencies, and the reason for its
variation level. Include the comparison and replay inputs used to check it.
For typography, show matched glyph crops and choose equally among the fonts the
user approves for that receipt family. Keep an explicit font override.

## Verification

For any code change, run and report:

1. `uv run ruff format --check .`
2. `uv run ruff check .`
3. `uv run pytest`

If formatting fails, run `uv run ruff format .` on the changed files and re-run.

## Agent workflow

This project defaults to Oscar, an orchestrator. Oscar delegates research to
Scout, implementation to Ivan, and risky decisions to Jester. Subagents inherit
the session model. Switch to the built-in `build` agent for small direct edits.

Agent definitions live in `.opencode/agents/`. Keep them provider-agnostic; do
not hardcode model IDs there.
