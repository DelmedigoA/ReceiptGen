# ReceiptGen catalog reference

Confirm the current consumers in the layout registry and resource loader
before editing a shared pool. Paths below describe the current repository
layout and may move when package modules are reorganized.

## Resource types

| Data | Current location | Use |
| --- | --- | --- |
| Base product and store lists | `src/receiptgen/resources/english/{products,stores}/names.txt` | UTF-8, one printed entry per line. Lists have no category field. |
| Family lists | `src/receiptgen/resources/english/<family>/{products,stores}/names.txt` | Use only when the current generator routes that family to its own catalog. |
| Merchant profiles | `profiles.json` below the selected resource directory | Structured merchants, menus, integer-cent prices, tax, and supported rules. |
| Fonts | `src/receiptgen/resources/english/fonts/` or a family font directory | Check the actual layout renderer for its selected font set. |

Inspect the loader's normalization and filters before drafting entries. The
current catalog loader strips each line, replaces one double space, drops
empty lines, keeps the first duplicate, and can filter product names at or
above the configured character limit. Store names do not use the product
length filter, but still need to fit in the rendered receipt.

The flat lists contain printable names only. A name that triggers a special
pricing rule must follow the exact marker expected by its consumer. Structured
profiles have their own exact references between products, combo rules, and
merchant IDs. Keep these contracts intact.

## Future locale work

The current release is English-only. A future language integration needs an
explicit end-to-end change: resource selection, merchant and product pools,
locale-specific formatting, fonts with required glyph coverage, text direction
when applicable, CLI and SDK options, and tests. A data-only catalog is not
language support by itself.

## Validation

1. Preserve existing order and line endings. Check UTF-8, blank rows,
   whitespace, control characters, and accidental separators.
2. Detect exact duplicates with the loader's normalization. Review likely
   near-duplicates using Unicode normalization, case folding, and punctuation
   cleanup, while keeping intentional variants.
3. Load every affected list through the runtime consumer and compare accepted
   entries with the additions. Report filtered entries explicitly.
4. Render fixed-seed receipts through every affected path. Check short and long
   names, glyph coverage, clipping, columns, and arithmetic. Use the project
   verification commands in [`../AGENTS.md`](../../../AGENTS.md).
