"""Generate US thermal receipt photos with the ReceiptGen Python SDK.

Examples:
    uv run python examples/generate_thermal.py --count 4 --seed 2
    uv run python examples/generate_thermal.py --count 8 --background auto
    uv run python examples/generate_thermal.py --flat --jpeg --out output/flat

For a vision-model extraction walkthrough, see docs/pydantic-ai-extraction.md.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from receiptgen import (
    LayoutConfig,
    NoiseConfig,
    PhotoConfig,
    ReceiptConfig,
    ReceiptGenerator,
    RotationConfig,
)

BACKGROUNDS = ("auto", "wood", "fabric", "desk", "tile", "paper")


def thermal_config(*, background: str = "wood", photo: bool = True) -> ReceiptConfig:
    """Return a reproducible English/US thermal receipt configuration."""
    return ReceiptConfig(
        layout=LayoutConfig.thermal(),
        language="english",
        faker_locale="en_US",
        direction="ltr",
        max_product_name_length=26,
        min_items=4,
        max_items=12,
        vat_rate=0.0825,
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
        photo=PhotoConfig(enabled=photo, background=background),
    )


def main() -> None:
    """Generate a batch of thermal receipts and JSON sidecars."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("output/thermal"),
        help="output directory (default: output/thermal)",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=4,
        help="number of receipts to generate (default: 4)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=0,
        help="base seed; consecutive receipts use seed, seed+1, ... (default: 0)",
    )
    parser.add_argument(
        "--background",
        choices=BACKGROUNDS,
        default="wood",
        help="tabletop surface for the camera pass (default: wood)",
    )
    parser.add_argument(
        "--flat",
        action="store_true",
        help="disable the camera pass and keep a flat receipt",
    )
    parser.add_argument(
        "--jpeg",
        action="store_true",
        help="save JPEG files instead of PNG",
    )
    args = parser.parse_args()

    if args.count < 1:
        parser.error("--count must be at least 1")

    config = thermal_config(background=args.background, photo=not args.flat)
    generator = ReceiptGenerator(config, seed=args.seed)
    args.out.mkdir(parents=True, exist_ok=True)

    for _ in range(args.count):
        receipt = generator.generate()
        if args.jpeg:
            path = args.out / f"thermal-{receipt.seed:06d}.jpg"
            receipt.image.convert("RGB").save(
                path,
                quality=90,
                optimize=True,
                progressive=True,
            )
        else:
            path = args.out / f"thermal-{receipt.seed:06d}.png"
            receipt.save(path)
        receipt.save_metadata(path)
        print(
            f"{path}  {receipt.image.width}x{receipt.image.height}  "
            f"{len(receipt.data.items)} items  ${receipt.data.total:.2f}  "
            f"seed={receipt.seed}  {'photo' if receipt.photo else 'flat'}"
        )


if __name__ == "__main__":
    main()
