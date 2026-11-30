"""Generator behaviour: consistency, determinism, totals, and output files."""

from __future__ import annotations

import io
import json
import re

import pytest
from PIL import Image

from receiptgen import ReceiptConfig, ReceiptGenerator, __version__
from receiptgen.assets import Catalog


def png_bytes(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_public_surface() -> None:
    assert __version__
    assert ReceiptConfig and ReceiptGenerator


def test_generate_returns_consistent_receipt(generator: ReceiptGenerator, config) -> None:
    receipt = generator.generate(seed=7)
    assert receipt.seed == 7
    assert isinstance(receipt.image, Image.Image)
    assert receipt.image.mode == "L"
    assert receipt.image.width == config.width
    assert receipt.image.height >= config.min_height

    data = receipt.data
    assert config.min_items <= len(data.items) <= config.max_items
    assert re.fullmatch(r"\d{2}/\d{2}/\d{4}", data.date)
    assert re.fullmatch(r"\d{16}", data.barcode)
    assert data.store and data.address and data.email and data.domain
    assert "\n" not in data.address
    assert "(" not in data.address and ")" not in data.address
    assert data.currency


def test_totals_are_arithmetically_consistent(generator: ReceiptGenerator) -> None:
    data = generator.generate(seed=21).data
    items_sum = round(sum(item.total for item in data.items), 2)
    assert data.subtotal == pytest.approx(items_sum, abs=0.011)
    assert data.vat == pytest.approx(round(data.subtotal * data.vat_rate, 2), abs=0.011)
    assert data.total == pytest.approx(data.subtotal + data.vat, abs=0.011)

    for item in data.items:
        assert item.total == pytest.approx(round(item.quantity * item.unit_price, 2), abs=0.011)
        assert item.quantity > 0
        assert item.unit_price > 0


def test_values_come_from_the_catalog(generator: ReceiptGenerator) -> None:
    catalog = Catalog.load()
    data = generator.generate(seed=8).data
    assert data.store in catalog.stores
    assert all(item.name in catalog.products for item in data.items)


def test_payment_details_match_method(generator: ReceiptGenerator) -> None:
    for seed in range(10):
        data = generator.generate(seed=seed).data
        if data.payment_method == "מזומן":
            assert data.card_last4 is None
        else:
            assert data.card_last4 is not None
            assert re.fullmatch(r"\d{4}", data.card_last4)


def test_same_seed_is_byte_identical(generator: ReceiptGenerator) -> None:
    first = generator.generate(seed=99)
    second = generator.generate(seed=99)
    assert first.data.as_dict() == second.data.as_dict()
    assert png_bytes(first.image) == png_bytes(second.image)


def test_different_seeds_differ(generator: ReceiptGenerator) -> None:
    first = generator.generate(seed=1)
    second = generator.generate(seed=2)
    assert first.data.as_dict() != second.data.as_dict()
    assert png_bytes(first.image) != png_bytes(second.image)


def test_unseeded_calls_advance_the_counter(config) -> None:
    generator = ReceiptGenerator(config, seed=500)
    first = generator.generate()
    second = generator.generate()
    assert first.seed == 500
    assert second.seed == 501


def test_generation_writes_nothing_to_disk(
    generator: ReceiptGenerator, tmp_path, monkeypatch
) -> None:
    monkeypatch.chdir(tmp_path)
    generator.generate(seed=3)
    assert list(tmp_path.iterdir()) == []


def test_save_supports_png_jpeg_and_pdf(generator: ReceiptGenerator, tmp_path) -> None:
    receipt = generator.generate(seed=11)

    png = receipt.save(tmp_path / "receipt.png")
    assert png.read_bytes().startswith(b"\x89PNG")
    with Image.open(png) as image:
        assert image.mode == "L"

    jpeg = receipt.save(tmp_path / "receipt.jpg")
    assert jpeg.read_bytes().startswith(b"\xff\xd8")
    with Image.open(jpeg) as image:
        assert image.mode == "RGB"

    pdf = receipt.save(tmp_path / "receipt.pdf")
    assert pdf.read_bytes().startswith(b"%PDF")


def test_metadata_sidecar_is_json(generator: ReceiptGenerator, tmp_path) -> None:
    receipt = generator.generate(seed=12)
    image_path = receipt.save(tmp_path / "r.png")
    metadata_path = receipt.save_metadata(image_path)

    assert metadata_path == tmp_path / "r.json"
    payload = json.loads(metadata_path.read_text(encoding="utf-8"))
    assert payload["seed"] == 12
    assert payload["image"] == "r.png"
    assert payload["store"] == receipt.data.store
    assert payload["items"][0]["name"] == receipt.data.items[0].name
    json.dumps(payload)  # must be serialisable without custom encoders


def test_degraded_copy_is_seeded_and_same_size(generator: ReceiptGenerator) -> None:
    receipt = generator.generate(seed=5)
    first = receipt.degraded()
    second = receipt.degraded()

    assert first.image.size == receipt.image.size
    assert first.image.mode == "L"
    assert first.data == receipt.data
    assert first.seed == receipt.seed
    assert first.image.tobytes() == second.image.tobytes()
