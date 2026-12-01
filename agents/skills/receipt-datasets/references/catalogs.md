# ReceiptGen catalog reference

Paths are relative to the ReceiptGen repository root. Confirm routing in the
current checkout before editing a shared pool.

## Formats and consumers

| Data | Location and contract |
| --- | --- |
| Base name lists | `src/receiptgen/resources/<language>/{products,stores}/names.txt`. UTF-8, one entry per line. Every nonempty line can become a printed name, including a header or comment. Lists have no category field. |
| Family name lists | The same structure under `<language>/<family>/`. `generator.py` routes Hebrew and English fast food and English restaurant to family lists. Check other consumers of the base lists before treating an edit as preset-local. |
| Merchant profiles | `profiles.json` in the resource folder selected by `profiles_for_preset` in `src/receiptgen/profiles.py`. The top-level object contains a `profiles` array. Each profile binds a fictional merchant and contact details to a menu, integer-cent prices, tax in basis points, and optional combo rules or market hours. Produce uses profiles directly. Other supported presets use them in semantic mode. Editing a flat list does not update a profile menu. |
| Fonts | `<language>/fonts/*.ttf` for the default `FontBook`. Inspect generator and renderer overrides for the target family. |

`Catalog.load` reads with UTF-8, splits lines, strips edges, and applies one
`.replace("  ", " ")` pass. It drops empty rows and preserves the first
occurrence of each resulting string. For products it also drops names whose
Python character count **equals or exceeds** `max_product_name_length`. Use
the effective `ReceiptConfig` value for every intended entry point. For
example, the base default is 20 and the thermal CLI sets 26. Store names
have no loader length filter, but still need to fit in print.

Inspect `content.py` and the family renderer for text that affects behavior.
The English fast-food list recognizes names ending in ` COMBO`
case-insensitively, and the Hebrew list recognizes `קומבו` at the end.
These names trigger pricing and modifiers. In profiles, combo parents and
included components reference exact product names. Produce requires market
hours and all three supported groups: weighed produce, unit produce, and
unit staples. Preserve existing price, quantity, and modifier rules.

## New-language coverage

- Build both base lists and supply licensed TrueType fonts covering the
  scripts, symbols, and mixed-script combinations in the data. Add family
  lists or profiles where the requested generation path actually uses them.
- Exercise a compatible preset with explicit `ReceiptConfig.language`,
  `faker_locale`, and `direction`. Use a Faker locale the installed package
  supports. Hebrew relies on RTL shaping. Keep text in logical character
  order and check how real receipts render digits, punctuation, and embedded
  Latin text.
- Separate catalog availability from full receipt localization. Presets can
  fix profile routing, labels, dates, phone formats, and currency regardless
  of the language folder. Inspect `config.py`, `cli.py`, `generator.py`,
  `content.py`, and the target renderer. Verify the requested entry point
  actually selects the new assets. If localization was requested, cover the
  visible fields and transaction conventions in that scope.

## Validation

1. **Preservation and format.** Compare with the pre-edit files, including the
   existing row order and line endings. Some legacy lists use CRLF. Check
   new rows for valid UTF-8, blanks, accidental whitespace, embedded line
   separators, and stray control characters. Preserve meaningful script
   marks and punctuation. For JSON, check that existing entries retain their
   values and order.
2. **Duplicates and coverage.** Compare additions with old rows and one
   another using the loader's exact cleanup. Use Unicode normalization,
   case-folding, or punctuation-insensitive comparison to flag likely
   near-duplicates for review. Preserve intentional variants. Audit
   representative categories, word lengths, and styles against the request.
   For profiles, check unique IDs, nonempty menus, unique product names
   within each profile, and valid prices and combo references.
3. **Runtime acceptance.** Use `uv run python` from the repo root to load
   lists via `Catalog.load(resource, max_product_name_length=limit)`, profile
   files via `load_profiles(resource)`, and preset-specific profile rules via
   `profiles_for_preset(preset)` where applicable. Compare accepted entries
   with the additions so silent filtering is visible. Ensure each requested
   store and item pool has usable entries and every new category has
   coverage after filtering. Report historical duplicates or filtered rows
   separately from issues introduced by the edit.
4. **Render and verify.** Generate a fixed-seed receipt through each affected
   path. Where sampling may miss edge cases, inject a small `Catalog` into
   `ReceiptGenerator` for a targeted render or select the relevant profile.
   Inspect short, long, and mixed-script entries for glyph coverage,
   shaping, clipping, and column overlap. Run the repository verification
   commands in `AGENTS.md` when code changes.
