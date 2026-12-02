# Extracting receipt data with Pydantic AI

This walkthrough sends a synthetic thermal receipt to a vision model through
[Pydantic AI](https://ai.pydantic.dev/) and gets validated JSON back. There is
no separate OCR step: the Pydantic schema is the contract, and the model reads
the image directly.

![Daily Basket receipt](examples/daily-basket.png)

The input is a flat ReceiptGen thermal receipt. The runnable script is
[`examples/pydantic_ai_extract.py`](../examples/pydantic_ai_extract.py), and the
full result is [`examples/daily-basket.json`](examples/daily-basket.json).

## The result

```json
{
  "title": "DAILY BASKET",
  "address": "270 Jason Drive, Spencerland, IA 54931",
  "store_num": 677,
  "items": [
    {
      "name": "2% Reduced Fat Milk",
      "amount": 2.0,
      "price_per_unit": 4.75,
      "unit_of_mesaurement": "unit",
      "total_price": 9.5
    },
    {
      "name": "Fuji Apples",
      "amount": 1.0,
      "price_per_unit": 12.7,
      "unit_of_mesaurement": "unit",
      "total_price": 12.7
    },
    {
      "name": "Tortilla Chips",
      "amount": 2.05,
      "price_per_unit": 6.23,
      "unit_of_mesaurement": "lb",
      "total_price": 12.77
    },
    {
      "name": "Hummus",
      "amount": 1.0,
      "price_per_unit": 4.71,
      "unit_of_mesaurement": "unit",
      "total_price": 4.71
    },
    {
      "name": "Olive Oil",
      "amount": 2.19,
      "price_per_unit": 6.9,
      "unit_of_mesaurement": "lb",
      "total_price": 15.11
    }
  ],
  "total_before_tax": 54.79,
  "tax_info": {
    "rate": 8.25,
    "of_type": "%"
  },
  "total_final": 59.31,
  "has_greeting": true
}
```

The arithmetic is internally consistent:

| Check | Printed | Verification |
| --- | --- | --- |
| Subtotal | `$54.79` | `9.50 + 12.70 + 12.77 + 4.71 + 15.11 = 54.79` |
| Tax | `8.25%` / `$4.52` | `54.79 × 0.0825 = 4.52` |
| Total | `$59.31` | `54.79 + 4.52 = 59.31` |

That makes the example useful as a smoke test: a model that returns plausible
but inconsistent rows is easy to catch.

## Schema

```python
from typing import Literal

from pydantic import BaseModel


class Item(BaseModel):
    name: str
    amount: float
    price_per_unit: float
    unit_of_mesaurement: str
    total_price: float


class Tax(BaseModel):
    rate: float
    of_type: Literal["additive", "%"]


class Extraction(BaseModel):
    title: str | None
    address: str | None
    store_num: int
    items: list[Item]
    total_before_tax: float
    tax_info: Tax
    total_final: float
    has_greeting: bool
```

The runnable script adds `Field(description=...)` hints to each field. Those
descriptions are optional, but they make the schema easier for a smaller model
to follow.

## Agent

```python
import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic_ai import Agent, BinaryContent
from pydantic_ai.models.openrouter import OpenRouterModelSettings

load_dotenv()
os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")

agent = Agent(
    model="openrouter:tencent/hy4-flash",
    output_type=Extraction,
    model_settings=OpenRouterModelSettings(
        openrouter_reasoning={"effort": "none"},
        openrouter_provider={"require_parameters": True},
    ),
)

image = BinaryContent(
    data=Path("docs/examples/daily-basket.png").read_bytes(),
    media_type="image/png",
)
result = agent.run_sync([image])

Path("output.json").write_text(
    result.output.model_dump_json(indent=2) + "\n",
    encoding="utf-8",
)
```

`openrouter_provider={"require_parameters": True}` keeps the request away from
providers that do not support structured outputs. `openrouter_reasoning=
{"effort": "none"}` is enough for a single receipt and keeps the call fast.

## Run it

From the repository root:

```bash
export OPENROUTER_API_KEY="..."
uv run --with pydantic-ai --with python-dotenv \
  python examples/pydantic_ai_extract.py \
  docs/examples/daily-basket.png \
  --output output/daily-basket-extraction.json
```

You can also put `OPENROUTER_API_KEY` in a `.env` file. The script loads it with
`python-dotenv`. Override the model with `--model` or `RECEIPT_MODEL`.

## Generate a fresh input

```bash
# Clean, flat receipt for OCR-style extraction
uv run receiptgen --layout thermal --no-photo --no-noise --no-rotation \
  --seed 2 -o /tmp/receipt.png

# Photo-realistic fast-food receipt for a harder vision test
uv run receiptgen --layout fast-food --photo --seed 2 -o /tmp/photo.png

uv run --with pydantic-ai --with python-dotenv \
  python examples/pydantic_ai_extract.py /tmp/photo.png
```

The photo pass adds perspective, folds, shadows, and uneven lighting, so it is
a better test of a model that will see phone photos in production. It is only
available for the fast-food layouts and always uses the single bundled
light-wood tabletop; there are no other surfaces.

## Notes and guardrails

- **Keep the original spelling if you need compatibility.** The field is
  `unit_of_mesaurement` in the original experiment. Rename it to
  `unit_of_measurement` in new code; the typo is preserved here to match the
  recorded output.
- **`store_num` is required.** Some receipts omit the store number. Make it
  `int | None` if your dataset contains those.
- **Tax is simplified.** `Tax` only models an additive amount or a percentage.
  Receipts with multiple tax lines, included tax, or tips need a richer schema.
- **Validate arithmetic.** Models can misread a row or copy a total from the
  wrong line. Check `sum(item.total_price)` against `total_before_tax`, and
  recompute tax and total when the printed values disagree.
- **Image quality matters.** Flat renders are the easy case. Test the camera
  pass before trusting a model on real phone photos.
- **Do not commit `.env` or API keys.** The example reads them from the
  environment only.
