"""Generate one receipt with the original Receipt class.

This only sequences the methods that already exist in src/receipt.py; it does
not add layout or content of its own.
"""

from src.receipt import Receipt


def main() -> None:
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

    receipt.image.save("receipt.png")
    print(f"wrote receipt.png ({receipt.image.width}x{receipt.image.height})")


if __name__ == "__main__":
    main()
