---
name: receipt-datasets
description: Enrich or validate ReceiptGen's English product, store, and merchant-profile data. Use this skill when editing resource catalogs or preparing future locale data.
---

# ReceiptGen Datasets

Work from the repository root. Read the
[project and agent guide](../../AGENTS.md) and the
[catalog reference](references/catalogs.md) first. If the change also alters a
receipt family's printed structure, use the
[receipt-layouts skill](../receipt-layouts/SKILL.md).

The current runtime is English-only. Future language support requires a
coordinated change to the generator, resources, and documentation; do not add
an inactive locale catalog as part of a data-only change.

## Choose the data change

- **Enrich a list or profile.** Identify the layout and generation path that
  reads it. Keep existing entries, spelling, order, and line endings intact.
  Append useful additions to the pool or profile used by that path.
- **Add a product category.** Fill a clear coverage gap. Add entries to a flat
  pool when the category is editorial. Use a structured field or family pool
  only when its consumer supports that distinction.
- **Prepare future locale data.** Follow the target locale's shopping habits,
  merchant names, idioms, prices, and print conventions. Include fonts and
  other resources only as part of an explicitly requested language integration.

## Build varied, usable entries

Check the existing pool before drafting. Vary the products and merchants as
well as their wording. Mix everyday entries with local references, fictional
brands, niche goods, and occasional playful inventions. Use abbreviations,
punctuation, digits, code-switching, and different name lengths where they fit
the request. Remove formulaic repetitions and superficial adjective or size
variants.

## Validate and report

- Preserve encoding, ordering, and line endings. Check blanks, whitespace,
  invalid characters, duplicates, and near-duplicates.
- Check the loader's exact normalization and length filters. Report entries
  that are dropped by the current consumer.
- For profiles, validate unique IDs, nonempty menus, unique product names,
  prices, tax rules, and combo references.
- Generate fixed-seed examples through each affected path and confirm printed
  names, quantities, and totals match the structured receipt data.
- Use `uv run ...` for Python tools. Report what changed and distinguish any
  pre-existing data issues from issues introduced by the edit.
