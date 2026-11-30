"""Generate one receipt with the original Receipt class.

This only sequences the methods that already exist in src/receipt.py; it does
not add layout or content of its own. Pass ``--noise`` to run the image through
the original Augraphy pipeline in src/transformations/custom_pipeline.py.
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from src.receipt import Receipt


def build_receipt() -> Receipt:
    """Call the receipt methods in the order the page is laid out."""
    receipt = Receipt(size=(448, 888))

    receipt.add_entity()
    receipt.add_detailes()
    receipt.add_domain()
    receipt.add_receipt_id()
    receipt.add_branch()
    receipt.add_checkout()
    receipt.add_date()
    receipt.add_dotted_lines_before_table()
    receipt.add_table()
    receipt.add_summary()
    receipt.add_barcode()
    receipt.crop_top_bottom_white_borders()
    return receipt


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Generate one synthetic receipt.")
    parser.add_argument(
        "-o",
        "--out",
        default="receipt.png",
        help="output file (default: receipt.png)",
    )
    parser.add_argument(
        "--noise",
        action="store_true",
        help="apply the original Augraphy ink pipeline",
    )
    args = parser.parse_args(argv)

    receipt = build_receipt()
    if args.noise:
        # Imported lazily so a plain receipt does not pay the Augraphy startup cost.
        from src.transformations.custom_pipeline import add_noise

        receipt.image = add_noise(receipt.image)

    receipt.image.save(args.out)
    mode = "noisy" if args.noise else "clean"
    print(f"wrote {args.out} ({receipt.image.width}x{receipt.image.height}, {mode})")


if __name__ == "__main__":
    main()
