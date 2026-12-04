"""Generate one clean receipt with the ReceiptGen Python SDK."""

from __future__ import annotations

from pathlib import Path

from receiptgen import NoiseConfig, ReceiptConfig, RotationConfig, generate_receipt


def main() -> None:
    """Generate and save one reproducible, clean receipt and its metadata."""
    config = ReceiptConfig(
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
    )
    receipt = generate_receipt(config, seed=22)

    image_path = Path("output/receipt.png")
    receipt.save(image_path)
    receipt.save_metadata(image_path)
    print(f"Saved {image_path} and its JSON metadata")


if __name__ == "__main__":
    main()
