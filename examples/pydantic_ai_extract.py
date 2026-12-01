"""Extract structured receipt data from an image with Pydantic AI.

The schema is the contract: the model receives the image bytes and returns
validated JSON with the merchant, line items, tax, and totals.

Run from the repository root after installing the example-only dependencies:

    uv run --with pydantic-ai --with python-dotenv \
        python examples/pydantic_ai_extract.py

Set ``OPENROUTER_API_KEY`` in your shell or in a ``.env`` file. Override the
default model with ``--model`` or the ``RECEIPT_MODEL`` environment variable.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from pydantic_ai import Agent, BinaryContent
from pydantic_ai.models.openrouter import OpenRouterModelSettings

DEFAULT_MODEL = "openrouter:tencent/hy4-flash"
DEFAULT_IMAGE = Path("docs/examples/daily-basket.png")
DEFAULT_OUTPUT = Path("output/daily-basket-extraction.json")


class Item(BaseModel):
    """One printed line item."""

    name: str = Field(description="Product name exactly as printed")
    amount: float = Field(description="Quantity, including weighed decimals")
    price_per_unit: float = Field(description="Unit price or price per pound")
    unit_of_mesaurement: str = Field(
        description="Printed unit, such as 'unit' or 'lb'; keeps the original spelling",
    )
    total_price: float = Field(description="Printed line total")


class Tax(BaseModel):
    """Tax line as printed on the receipt."""

    rate: float = Field(description="Tax rate, for example 8.25")
    of_type: Literal["additive", "%"] = Field(
        description="Whether the rate is an additive amount or a percentage",
    )


class Extraction(BaseModel):
    """Validated fields extracted from one receipt image."""

    title: str | None = Field(description="Merchant name")
    address: str | None = Field(description="Merchant address")
    store_num: int = Field(description="Store number")
    items: list[Item]
    total_before_tax: float = Field(description="Printed subtotal before tax")
    tax_info: Tax
    total_final: float = Field(description="Printed final total")
    has_greeting: bool = Field(description="Whether a thank-you greeting is printed")


def _media_type(path: Path) -> str:
    """Return the MIME type for a supported receipt image."""
    suffix = path.suffix.lower()
    if suffix == ".png":
        return "image/png"
    if suffix in {".jpg", ".jpeg"}:
        return "image/jpeg"
    raise ValueError(f"unsupported image type {suffix!r}; use PNG or JPEG")


def main() -> None:
    """Run the extraction and write the JSON result."""
    load_dotenv()
    os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "image",
        nargs="?",
        type=Path,
        default=DEFAULT_IMAGE,
        help=f"receipt image (default: {DEFAULT_IMAGE})",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"JSON output path (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "--model",
        default=os.getenv("RECEIPT_MODEL", DEFAULT_MODEL),
        help=f"Pydantic AI model name (default: {DEFAULT_MODEL})",
    )
    args = parser.parse_args()

    if not args.image.is_file():
        parser.error(f"image not found: {args.image}")
    try:
        media_type = _media_type(args.image)
    except ValueError as exc:
        parser.error(str(exc))

    agent = Agent(
        model=args.model,
        output_type=Extraction,
        model_settings=OpenRouterModelSettings(
            openrouter_reasoning={"effort": "none"},
            openrouter_provider={"require_parameters": True},
        ),
    )

    image = BinaryContent(
        data=args.image.read_bytes(),
        media_type=media_type,
    )
    result = agent.run_sync([image])

    payload = result.output.model_dump_json(indent=2)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(payload + "\n", encoding="utf-8")

    print(payload)
    print(f"\nWrote {args.output}")


if __name__ == "__main__":
    main()
