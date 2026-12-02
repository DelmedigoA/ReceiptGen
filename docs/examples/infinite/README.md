# Infinite layout examples

These eight receipts were rendered with the mixed-language `infinite` preset.
Scanner noise and rotation are disabled so the section order and typography
are easy to inspect. The full-size images and matching JSON carry the same
seeds and settings.

![Eight infinite receipts in English and Hebrew](contact-sheet.png)

| Seed | Language | Transaction | Header / items / totals | Files |
| ---: | --- | --- | --- | --- |
| 0 | English | Restaurant check | classic / thermal / fast_food | [PNG](restaurant.png) · [JSON](restaurant.json) |
| 4 | English | Thermal retail | classic / legacy / thermal | [PNG](retail-thermal.png) · [JSON](retail-thermal.json) |
| 11 | Hebrew | Classic retail | classic / fast_food / thermal | [PNG](retail-classic.png) · [JSON](retail-classic.json) |
| 5 | Hebrew | Legacy retail | produce / classic / restaurant | [PNG](retail-legacy.png) · [JSON](retail-legacy.json) |
| 1 | English | Produce checkout | thermal / produce / classic | [PNG](produce.png) · [JSON](produce.json) |
| 10 | English | Fast-food order | produce / fast_food / restaurant | [PNG](fast-food-english.png) · [JSON](fast-food-english.json) |
| 6 | Hebrew | Fast-food order | fast_food / thermal / restaurant | [PNG](fast-food-hebrew.png) · [JSON](fast-food-hebrew.json) |
| 18 | Hebrew | Pickup number first | thermal / thermal / classic | [PNG](fast-food-hebrew-pickup-first.png) · [JSON](fast-food-hebrew-pickup-first.json) |

Replay an individual receipt with the same seed and capture flags. For example,
seed 18 places the pickup number before the store name on a Hebrew fast-food
order.

```sh
uv run --locked receiptgen --layout infinite --seed 18 --no-noise --no-rotation --json \
  -o /tmp/fast-food-hebrew-pickup-first.png
```

The `layout` object in each sidecar describes the reusable design. Its
`settings` object holds the configuration for whole-receipt replay.
