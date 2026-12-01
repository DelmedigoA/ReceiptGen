---
name: receipt-datasets
description: Enrich or validate ReceiptGen product, store, and merchant-profile datasets, add content categories, or create a complete catalog for a new language.
---

# ReceiptGen Datasets

Work from the ReceiptGen repository root. Read the root `AGENTS.md` and the
[catalog reference](references/catalogs.md) for the files and consumers in
scope. Use the receipt-layouts workflow if the request also changes a receipt
family's layout.

## Choose the edit

- **Enrich a list or profile.** Identify the language, preset, and generation
  mode that should use it. Keep existing entries, spelling, order, and file
  formatting intact. Append additions to the relevant pool or profile.
- **Add a category.** Fill a meaningful coverage gap, such as bakery goods,
  repair supplies, or regional street snacks. Add names to the flat product
  pool when the category is editorial. Use existing structured fields or a
  preset-specific resource only when its consumer supports that distinction.
- **Add a language.** Build independent store and product pools for the target
  region and use case. Use existing catalogs to understand format and breadth.
  Draw the actual entries from the new locale's own shopping habits, foods,
  merchant naming, idioms, and print conventions. Include fonts and any
  preset-specific resources needed for the requested generation path.

## Generate for variety

Look for gaps in the existing pool before drafting. Vary what the entries
refer to as well as how they read. Mix everyday staples and familiar store
names with niche goods, local references, playful signage, fictional brands,
and odd or humorous inventions. Invented products and merchants are welcome.

Use local expressions, abbreviations, code-switching, transliteration,
intentional spelling variants, punctuation, digits, and a range of lengths.
Make variants earn their place through a distinct reading, register, or
rendering case. Read the batch together and prune repeated stems, formulaic
names, and rows that differ only by interchangeable adjectives, flavors, or
sizes.

## Verify and report

Follow the [validation checklist](references/catalogs.md#validation) for each
affected resource and preset. Report raw additions, usable additions per
consumer, intentional variants, and any pre-existing defects you observed.
Appending to a sampled pool can change outputs for old seeds. If the request
requires byte-identical replay, keep the original pool active for existing
callers and use an explicit opt-in pool through the existing catalog injection
path, or agree on a migration before changing the default pool.
