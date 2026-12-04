"""Domain models and file output."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from receiptgen import LineItem, ReceiptData, ReceiptGenerator


def test_line_item_validates_values() -> None:
    """Quantities and prices cannot be negative."""
    with pytest.raises(ValidationError):
        LineItem(code="1", name="x", quantity=0, unit_price=1, total=0)
    with pytest.raises(ValidationError):
        LineItem(code="1", name="x", quantity=1, unit_price=-1, total=0)


def test_receipt_data_serializes_to_json_ready_values(generator: ReceiptGenerator) -> None:
    """Model dumping converts tuples to lists for JSON consumers."""
    data = generator.generate(seed=12).data

    payload = data.as_dict()

    assert isinstance(payload["items"], list)
    assert payload["items"][0]["name"] == data.items[0].name
    assert isinstance(data, ReceiptData)


def test_save_writes_png_jpeg_and_pdf(
    generator: ReceiptGenerator,
    tmp_path: Path,
) -> None:
    """Pillow formats are selected from the suffix or an explicit format."""
    receipt = generator.generate(seed=13)

    png = receipt.save(tmp_path / "nested" / "receipt.png")
    jpeg = receipt.save(tmp_path / "receipt.jpg")
    pdf = receipt.save(tmp_path / "receipt.pdf")

    assert png.read_bytes().startswith(b"\x89PNG")
    assert jpeg.read_bytes().startswith(b"\xff\xd8")
    assert pdf.read_bytes().startswith(b"%PDF")


def test_save_accepts_an_explicit_format(
    generator: ReceiptGenerator,
    tmp_path: Path,
) -> None:
    """An explicit format wins when the path has no useful suffix."""
    receipt = generator.generate(seed=14)

    target = receipt.save(tmp_path / "receipt.data", format="png")

    assert target.read_bytes().startswith(b"\x89PNG")


def test_metadata_sidecar_contains_seed_and_data(
    generator: ReceiptGenerator,
    tmp_path: Path,
) -> None:
    """The JSON sidecar mirrors the receipt data and output file name."""
    receipt = generator.generate(seed=15)
    image_path = receipt.save(tmp_path / "receipt.png")

    metadata_path = receipt.save_metadata(image_path)
    payload = json.loads(metadata_path.read_text(encoding="utf-8"))

    assert metadata_path.name == "receipt.json"
    assert payload["seed"] == 15
    assert payload["noisy"] is False
    assert payload["rotated"] is False
    assert payload["wrinkles"] is False
    assert payload["background"] is False
    assert payload["image"] == "receipt.png"
    assert payload["layout"]["preset"] == receipt.layout.preset
    assert payload["layout"]["width"] == receipt.layout.width
    assert payload["total"] == receipt.data.total
    assert payload["items"][0]["code"] == receipt.data.items[0].code


def test_generated_receipt_is_immutable(generator: ReceiptGenerator) -> None:
    """The result object is safe to share between consumers."""
    receipt = generator.generate(seed=16)

    with pytest.raises(AttributeError):
        receipt.seed = 17  # type: ignore[misc]
