"""Exercise the localized Singapore tea-bar queue ticket."""

from __future__ import annotations

import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest

from receiptgen import ReceiptConfig, ReceiptGenerator
from receiptgen.cli import main
from receiptgen.config import NoiseConfig, PhotoConfig, RotationConfig
from receiptgen.layout import RANDOM_PRESETS, LayoutConfig, LayoutPreset


def _config(language: str | None = None, **overrides: object) -> ReceiptConfig:
    """Return a clean tea-bar layout in the requested language."""
    values: dict[str, object] = {
        "layout": LayoutConfig.tea_bar(),
        "photo": PhotoConfig(enabled=False),
        "noise": NoiseConfig(enabled=False),
        "rotation": RotationConfig(enabled=False),
        **overrides,
    }
    if language is not None:
        values["language"] = language
    return ReceiptConfig(**values)  # type: ignore[arg-type]


@pytest.mark.parametrize("language", ["english", "hebrew"])
def test_tea_bar_replays_and_reconciles(language: str) -> None:
    """Seed replay preserves the paper geometry and the printed arithmetic."""
    config = _config(language)
    first = ReceiptGenerator(config).generate(seed=22)
    second = ReceiptGenerator(config).generate(seed=22)
    check = first.data.tea_bar

    assert first.layout.preset is LayoutPreset.TEA_BAR
    assert RANDOM_PRESETS == (LayoutPreset.LEGACY, LayoutPreset.CLASSIC)
    assert check is not None
    assert first.image.width == 530
    assert 1080 <= first.image.height <= 1140
    assert not first.photo and not first.noisy and not first.rotated
    assert first.image.getpixel((0, 0)) == 255
    assert first.data == second.data
    assert first.image.tobytes() == second.image.tobytes()
    assert check.queue_no.isdigit() and len(check.queue_no) == 3
    assert check.discount_rate in {5, 10}
    assert 1 <= check.shift <= 3
    assert len(check.footer) == 2
    assert check.language == language

    cents = Decimal("0.01")
    subtotal = sum((Decimal(str(item.total)) for item in first.data.items), Decimal(0))
    discount = (subtotal * check.discount_rate / 100).quantize(cents, rounding=ROUND_HALF_UP)
    taxable = subtotal - discount
    tax = (taxable * Decimal(str(first.data.vat_rate))).quantize(cents, rounding=ROUND_HALF_UP)
    assert Decimal(str(first.data.subtotal)) == subtotal
    assert Decimal(str(check.discount)) == discount
    assert Decimal(str(check.subtotal_after_discount)) == taxable
    assert Decimal(str(first.data.vat)) == tax
    assert Decimal(str(first.data.total)) == taxable + tax


def test_tea_bar_language_defaults() -> None:
    """English is the default and Hebrew is an explicit RTL variant."""
    english = ReceiptGenerator(ReceiptConfig(layout=LayoutConfig.tea_bar()), seed=7).generate()
    hebrew = ReceiptGenerator(_config("hebrew"), seed=7).generate()

    assert english.data.tea_bar is not None
    assert english.data.tea_bar.language == "english"
    assert english.data.vat_rate == 0.09
    assert english.data.store == "MOSS LEAF TEA BAR"
    assert hebrew.data.tea_bar is not None
    assert hebrew.data.tea_bar.language == "hebrew"
    assert hebrew.data.vat_rate == 0.18
    assert any("\u0590" <= char <= "\u05ff" for char in hebrew.data.store)
    assert any("\u0590" <= char <= "\u05ff" for char in hebrew.data.tea_bar.cashier)
    assert hebrew.data.tea_bar.order_type in {"לקחת", "במקום"}
    assert english.data.tea_bar.order_type in {"Take Away", "Dine In"}


def test_tea_bar_cli_sidecar_and_item_range(tmp_path: Path) -> None:
    """The CLI renders a clean sidecar with the requested number of tea rows."""
    target = tmp_path / "tea-bar.png"
    assert (
        main(
            [
                "--layout",
                "tea-bar",
                "--seed",
                "22",
                "--items",
                "3",
                "--no-noise",
                "--no-rotation",
                "--json",
                "--quiet",
                "-o",
                str(target),
            ]
        )
        == 0
    )
    sidecar = json.loads(target.with_suffix(".json").read_text(encoding="utf-8"))
    assert sidecar["layout"]["preset"] == "tea-bar"
    assert sidecar["photo"] is False
    assert len(sidecar["items"]) == 3
    assert sidecar["tea_bar"]["discount_rate"] == 5
    assert target.is_file()


def test_tea_bar_hebrew_cli(tmp_path: Path) -> None:
    """The CLI accepts the Hebrew tea-bar variant."""
    target = tmp_path / "tea-bar-he.png"
    assert (
        main(
            [
                "--layout",
                "tea-bar",
                "--language",
                "hebrew",
                "--seed",
                "22",
                "--no-noise",
                "--no-rotation",
                "--json",
                "--quiet",
                "-o",
                str(target),
            ]
        )
        == 0
    )
    sidecar = json.loads(target.with_suffix(".json").read_text(encoding="utf-8"))
    assert sidecar["layout"]["preset"] == "tea-bar"
    assert sidecar["tea_bar"]["language"] == "hebrew"
    assert sidecar["vat_rate"] == 0.18


def test_tea_bar_rejects_camera_background() -> None:
    """The flat paper layout does not accept the fast-food camera pass."""
    with pytest.raises(ValueError, match="camera pass is only available"):
        ReceiptConfig(layout=LayoutConfig.tea_bar(), photo=PhotoConfig(enabled=True))
