"""Exercise the localized discounted table-service receipt."""

from __future__ import annotations

import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest

from receiptgen import ReceiptConfig, ReceiptGenerator
from receiptgen.cli import main
from receiptgen.config import NoiseConfig, PhotoConfig, RotationConfig
from receiptgen.layout import RANDOM_PRESETS, LayoutConfig, LayoutPreset


def _config(language: str | None = None) -> ReceiptConfig:
    """Return a clean table-service layout in the requested language."""
    values: dict[str, object] = {
        "layout": LayoutConfig.table_service(),
        "photo": PhotoConfig(enabled=False),
        "noise": NoiseConfig(enabled=False),
        "rotation": RotationConfig(enabled=False),
    }
    if language is not None:
        values["language"] = language
    return ReceiptConfig(**values)  # type: ignore[arg-type]


@pytest.mark.parametrize("language", ["english", "hebrew"])
def test_table_service_totals_and_replay(language: str) -> None:
    """Seed replay preserves the 530 x 1050 form and correct discount arithmetic."""
    config = _config(language)
    first = ReceiptGenerator(config).generate(seed=22)
    second = ReceiptGenerator(config).generate(seed=22)
    data = first.data
    check = data.table_service
    assert check is not None
    assert first.layout.preset is LayoutPreset.TABLE_SERVICE
    assert RANDOM_PRESETS == (LayoutPreset.LEGACY, LayoutPreset.CLASSIC)
    assert first.image.size == (530, 1050)
    assert not first.photo and not first.noisy and not first.rotated
    assert first.image.getpixel((0, 0)) == 255
    assert first.data == second.data
    assert first.image.tobytes() == second.image.tobytes()

    cents = Decimal("0.01")
    subtotal = sum((Decimal(str(item.total)) for item in data.items), Decimal(0))
    discount = (subtotal * check.discount_rate / 100).quantize(cents, rounding=ROUND_HALF_UP)
    after_discount = subtotal - discount
    assert Decimal(str(data.subtotal)) == subtotal
    assert Decimal(str(check.discount)) == discount
    assert Decimal(str(check.saved)) == discount
    if language == "hebrew":
        assert check.discount_rate == 15 and check.vat_included
        assert "תל אביב" in data.address and data.phone.startswith("03-")
        assert int(data.date.split("/")[-1]) >= 2025
        assert data.vat_rate == 0.18
        assert all(Decimal(str(item.total)) % 1 == 0 for item in data.items)
        tax = (
            after_discount * Decimal(str(data.vat_rate)) / (1 + Decimal(str(data.vat_rate)))
        ).quantize(cents, rounding=ROUND_HALF_UP)
        assert Decimal(str(data.total)) == after_discount
    else:
        assert check.discount_rate == 50 and not check.vat_included
        tax = (after_discount * Decimal(str(data.vat_rate))).quantize(cents, rounding=ROUND_HALF_UP)
        assert Decimal(str(data.total)) == after_discount + tax
    assert Decimal(str(data.vat)) == tax


def test_table_service_flat_by_default_and_language_override() -> None:
    """The family defaults to a clean English print and accepts Hebrew explicitly."""
    english = ReceiptGenerator(
        ReceiptConfig(layout=LayoutConfig.table_service()), seed=7
    ).generate()
    hebrew = ReceiptGenerator(_config("hebrew"), seed=7).generate()

    assert english.photo is False
    assert english.noisy is False and english.rotated is False
    assert english.data.table_service is not None
    assert hebrew.data.table_service is not None
    assert any("\u0590" <= char <= "\u05ff" for char in hebrew.data.store)
    assert not hebrew.data.table_service.server.isascii()


def test_table_service_rejects_camera_background() -> None:
    """The plain-paper layout does not enable the camera background."""
    with pytest.raises(ValueError, match="camera pass is only available"):
        ReceiptConfig(layout=LayoutConfig.table_service(), photo=PhotoConfig(enabled=True))


def test_table_service_cli_metadata_and_font_override(tmp_path: Path) -> None:
    """CLI renders localized metadata with a caller-selected bundled typeface."""
    target = tmp_path / "check.png"
    font = Path("src/receiptgen/resources/hebrew/fonts/gishabd.ttf").resolve()
    assert (
        main(
            [
                "--layout",
                "table-service",
                "--language",
                "hebrew",
                "--table-service-font",
                str(font),
                "--seed",
                "22",
                "--json",
                "--quiet",
                "-o",
                str(target),
            ]
        )
        == 0
    )
    sidecar = json.loads(target.with_suffix(".json").read_text())
    assert sidecar["layout"]["preset"] == "table-service"
    assert sidecar["photo"] is False
    assert sidecar["table_service"]["discount_rate"] == 15
    assert sidecar["table_service"]["vat_included"] is True
    assert target.is_file()
