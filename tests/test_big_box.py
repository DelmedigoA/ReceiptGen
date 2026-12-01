"""Verify the big-box transaction and its English and Hebrew layouts."""

from __future__ import annotations

import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Literal

import pytest
from PIL import ImageOps

from receiptgen import FontBook, ReceiptConfig, ReceiptGenerator
from receiptgen.canvas import Canvas
from receiptgen.cli import main
from receiptgen.config import NoiseConfig, PhotoConfig, RotationConfig
from receiptgen.layout import BIG_BOX_SECTIONS, RANDOM_PRESETS, LayoutConfig, LayoutPreset
from receiptgen.resources import language_dir

_FLAT = {
    "noise": NoiseConfig(enabled=False),
    "rotation": RotationConfig(enabled=False),
}


def test_big_box_reconciles_gift_card_tax_and_cash() -> None:
    """The sales tax excludes the gift card and the reload equals the item price."""
    layout = LayoutConfig.big_box()
    assert RANDOM_PRESETS == (LayoutPreset.LEGACY, LayoutPreset.CLASSIC)
    default = ReceiptGenerator(ReceiptConfig(layout=layout, **_FLAT)).generate(seed=22)
    assert default.data.vat == 0
    assert len(default.data.items) == 1
    assert not default.photo

    generator = ReceiptGenerator(ReceiptConfig(layout=layout, min_items=1, max_items=7, **_FLAT))
    counts = set()
    for seed in range(16):
        receipt = generator.generate(seed=seed)
        data = receipt.data
        checkout = data.big_box
        assert checkout is not None
        assert receipt.layout.sections == BIG_BOX_SECTIONS
        assert 380 <= receipt.layout.width <= 420

        card, *merchandise = data.items
        assert not card.weighed
        assert card.name == "GIFT CARD"
        assert card.total == checkout.activation_amount == checkout.ending_balance
        assert checkout.beginning_balance == 0
        assert len(checkout.account_last_four) == 4
        assert checkout.account_last_four.isdigit()
        assert checkout.currency == "USD"
        counts.add(len(data.items))

        taxable = sum(Decimal(str(item.total)) for item in merchandise)
        tax = (taxable * Decimal("0.075")).quantize(Decimal("0.01"), ROUND_HALF_UP)
        subtotal = taxable + Decimal(str(card.total))
        assert Decimal(str(data.subtotal)) == subtotal
        assert Decimal(str(data.vat)) == tax
        assert Decimal(str(data.total)) == subtotal + tax
        assert Decimal(str(checkout.cash_tendered)) - (subtotal + tax) == Decimal(
            str(checkout.change)
        )
        assert data.barcode == f"{data.branch}{data.checkout}{data.receipt_id}"
    assert len(counts) >= 4


@pytest.mark.parametrize("language", ["english", "hebrew"])
def test_big_box_print_columns_and_narrow_paper(
    language: Literal["english", "hebrew"], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Labels and amounts appear on opposite edges and the paper grows to fit the footer."""
    printed: list[tuple[str, int, int]] = []
    text_at = Canvas.text_at

    def record(self: Canvas, text: str, *, x: int, **kwargs: object) -> None:
        printed.append((text, x, self.y))
        text_at(self, text, x=x, **kwargs)

    monkeypatch.setattr(Canvas, "text_at", record)
    generator = ReceiptGenerator(
        ReceiptConfig(
            layout=LayoutConfig.big_box(),
            language=language,
            min_items=40,
            max_items=40,
            width=200,
            height=200,
            **_FLAT,
        )
    )
    receipt = generator.generate(seed=22)
    data = receipt.data
    checkout = data.big_box
    assert checkout
    hebrew = language == "hebrew"
    assert generator.config.direction == ("rtl" if hebrew else "ltr")
    assert data.payment_method == ("מזומן" if hebrew else "CASH")
    label = "סה״כ בדולר" if hebrew else "TOTAL"
    position = next(i for i, (text, _, _) in enumerate(printed) if text == label)
    _, label_x, label_y = printed[position]
    total, total_x, total_y = printed[position + 1]
    assert total == f"{data.total:.2f}"
    assert total_y == label_y
    assert (label_x > total_x) == hebrew

    expected_mask = "*" * 12 + checkout.account_last_four
    assert any(expected_mask in text for text, _, _ in printed)
    assert receipt.image.height > receipt.layout.height
    bounds = ImageOps.invert(receipt.image).getbbox()
    assert bounds is not None
    left, top, right, bottom = bounds
    assert 0 < left < right < receipt.layout.width
    assert 0 < top < bottom < receipt.image.height


def test_big_box_camera_and_font_overrides_preserve_content() -> None:
    """Appearance changes do not shift the seeded transaction or alter replay."""
    layout = LayoutConfig.big_box()
    flat = ReceiptGenerator(ReceiptConfig(layout=layout, **_FLAT))
    replay = flat.generate(seed=22)
    assert replay.image.tobytes() == flat.generate(seed=22, layout=replay.layout).image.tobytes()

    alternate_font = language_dir("english") / "fast_food/fonts/IBMPlexMono-Regular.ttf"
    alternate = ReceiptGenerator(flat.config, fonts=FontBook((alternate_font,))).generate(seed=22)
    assert alternate.data == replay.data
    assert alternate.image.tobytes() != replay.image.tobytes()

    camera = ReceiptGenerator(ReceiptConfig(layout=layout, photo=PhotoConfig()))
    photo = camera.generate(seed=22)
    assert photo.data == replay.data
    assert photo.photo and not photo.noisy and not photo.rotated
    assert photo.image.tobytes() == camera.generate(seed=22).image.tobytes()


@pytest.mark.parametrize(
    ("variant", "language"), [("big-box", "english"), ("big-box-hebrew", "hebrew")]
)
def test_big_box_cli_exports_both_variants(tmp_path: Path, variant: str, language: str) -> None:
    """Each CLI name exports the same schema with its own print language."""
    target = tmp_path / f"{variant}.png"
    assert (
        main(
            [
                "--layout",
                variant,
                "--items",
                "3",
                "--seed",
                "22",
                "--json",
                "--no-photo",
                "--no-noise",
                "--no-rotation",
                "-o",
                str(target),
            ]
        )
        == 0
    )
    assert target.is_file()
    sidecar = json.loads(target.with_suffix(".json").read_text(encoding="utf-8"))
    assert sidecar["image"] == target.name
    assert sidecar["layout"]["preset"] == "big-box"
    assert len(sidecar["items"]) == 3
    assert sidecar["big_box"]["language"] == language
