"""Verify the produce preset from priced line items through rendering and JSON."""

from __future__ import annotations

import json
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest
from PIL import Image, ImageOps

from receiptgen import Catalog, FontBook, ReceiptConfig, ReceiptGenerator
from receiptgen.canvas import Canvas
from receiptgen.cli import main
from receiptgen.config import NoiseConfig, PhotoConfig, RotationConfig, SemanticConfig
from receiptgen.layout import PRODUCE_SECTIONS, RANDOM_PRESETS, LayoutConfig, LayoutPreset
from receiptgen.profiles import profiles_for_preset
from receiptgen.resources import language_dir

_FLAT = {
    "noise": NoiseConfig(enabled=False),
    "rotation": RotationConfig(enabled=False),
}


def test_produce_defaults_and_baskets() -> None:
    """Seeded market baskets have a bounded produce share and majority weighed produce."""
    config = ReceiptConfig(layout=LayoutConfig.produce(), **_FLAT)
    generator = ReceiptGenerator(config)
    profiles = {
        profile.profile_id: profile for profile in profiles_for_preset(LayoutPreset.PRODUCE)
    }
    assert RANDOM_PRESETS == (LayoutPreset.LEGACY, LayoutPreset.CLASSIC)
    assert (config.language, config.faker_locale, config.direction) == ("english", "en_US", "ltr")
    sizes = set()
    merchants = set()
    cent = Decimal("0.01")
    for seed in range(32):
        receipt = generator.generate(seed=seed)
        data = receipt.data
        checkout = data.produce
        assert checkout is not None
        profile = profiles[checkout.profile_id]
        assert receipt.layout.sections == PRODUCE_SECTIONS
        assert 380 <= receipt.layout.width <= 420
        assert not receipt.photo
        assert data.store == profile.store and data.address == profile.address
        assert data.time is not None and profile.hours is not None
        hour = datetime.strptime(data.time, "%I:%M%p").hour
        assert profile.hours.opens <= hour < profile.hours.closes
        count = len(data.items)
        sizes.add(count)
        merchants.add(checkout.profile_id)
        assert len({item.code for item in data.items}) == count
        produce = [item for item in data.items if item.category == "produce"]
        weighed = [item for item in produce if item.weighed]
        assert 0.60 <= len(produce) / count <= 0.80
        assert len(weighed) > len(produce) / 2
        assert all(item.category == "produce" for item in data.items if item.weighed)

        subtotal = Decimal("0")
        for item in data.items:
            quantity = Decimal(str(item.quantity))
            if item.weighed:
                assert item.weight_unit == "lb" and 0.35 <= item.quantity <= 3.00
                assert quantity == quantity.quantize(cent)
            else:
                assert item.weight_unit is None and item.quantity in (1, 2, 3)
            row = (quantity * Decimal(str(item.unit_price))).quantize(cent, ROUND_HALF_UP)
            assert row == Decimal(str(item.total))
            subtotal += row

        cash = Decimal(str(checkout.cash_tendered))
        assert Decimal(str(data.subtotal)) == Decimal(str(data.total)) == subtotal
        assert data.vat == data.vat_rate == 0
        assert data.payment_method == "CASH"
        assert cash % 5 == 0 and 0 <= cash - subtotal < 5
        assert Decimal(str(checkout.change)) == cash - subtotal
        assert checkout.item_count == sum(
            1 if item.weighed else int(item.quantity) for item in data.items
        )

    assert sizes == set(range(12, 19))
    assert merchants == set(profiles)


@pytest.mark.parametrize("item_count", [1, 2, 45])
def test_produce_explicit_count_and_minimum_width(item_count: int) -> None:
    """Small baskets and orders exceeding a product pool fit on narrow paper."""
    generator = ReceiptGenerator(
        ReceiptConfig(
            layout=LayoutConfig.produce(),
            width=200,
            height=200,
            min_items=item_count,
            max_items=item_count,
            **_FLAT,
        )
    )
    receipt = generator.generate(seed=3)
    assert len(receipt.data.items) == item_count
    produce_count = sum(item.category == "produce" for item in receipt.data.items)
    if item_count <= 2:
        assert produce_count == 1
    else:
        assert 0.60 <= produce_count / item_count <= 0.80
        assert len({item.code for item in receipt.data.items}) < item_count
    bounds = ImageOps.invert(receipt.image).getbbox()
    assert bounds is not None
    left, top, right, bottom = bounds
    assert 5 <= left < right <= receipt.layout.width - 8
    assert top >= 30 and receipt.image.height - bottom >= 11
    if item_count == 45:
        assert receipt.image.height > receipt.layout.height


def test_produce_render_prints_the_checkout_values(monkeypatch: pytest.MonkeyPatch) -> None:
    """The render uses the same weights, prices, and cash amounts serialized to JSON."""
    printed: list[str] = []
    text_at = Canvas.text_at

    def record(self: Canvas, text: str, **kwargs: object) -> None:
        if not printed or printed[-1] != text:
            printed.append(text)
        text_at(self, text, **kwargs)

    monkeypatch.setattr(Canvas, "text_at", record)
    receipt = ReceiptGenerator(ReceiptConfig(layout=LayoutConfig.produce(), **_FLAT)).generate(
        seed=22
    )
    data = receipt.data
    checkout = data.produce
    assert checkout is not None
    assert [line for line in printed if "/LB" in line] == [
        f"{item.quantity:.2f}LB @ {item.unit_price:.2f}/LB" for item in data.items if item.weighed
    ]
    assert printed[printed.index("SUBTOTAL") : printed.index(f"ITEMS {checkout.item_count}")] == [
        "SUBTOTAL",
        f"${data.subtotal:.2f}",
        "TOTAL",
        f"${data.total:.2f}",
        "CASH",
        f"${checkout.cash_tendered:.2f}",
        "CHANGE",
        f"${checkout.change:.2f}",
    ]
    assert printed.index(checkout.hours) < printed.index(data.items[0].name)
    assert checkout.cashier and checkout.cashier in printed
    assert f"www.{data.domain}" in printed
    for item in data.items:
        assert item.name in printed
        if item.quantity > 1 and not item.weighed:
            detail = (
                f"{item.quantity:.0f}EA @ {item.unit_price:.2f}/EA"
                if item.category == "produce"
                else f"{item.quantity:.0f} @ {item.unit_price:.2f}"
            )
            assert detail in printed


def test_produce_appearance_overrides_keep_data_and_replay() -> None:
    """Camera and font changes stay independent of all transaction fields."""
    layout = LayoutConfig.produce()
    generator = ReceiptGenerator(ReceiptConfig(layout=layout, **_FLAT))
    flat = generator.generate(seed=22)
    replay = generator.generate(seed=22, layout=flat.layout)
    assert replay.image.tobytes() == flat.image.tobytes() and replay.data == flat.data

    font = language_dir("english") / "fast_food/fonts/IBMPlexMono-Regular.ttf"
    alternative_font = ReceiptGenerator(
        ReceiptConfig(layout=layout, **_FLAT), fonts=FontBook((font,))
    ).generate(seed=22)
    assert alternative_font.data == flat.data
    assert alternative_font.image.tobytes() != flat.image.tobytes()

    camera = ReceiptGenerator(ReceiptConfig(layout=layout, photo=PhotoConfig()))
    photo = camera.generate(seed=22)
    assert photo.data == flat.data and photo.layout == flat.layout
    assert photo.photo and not photo.noisy and not photo.rotated
    assert photo.image.tobytes() == camera.generate(seed=22).image.tobytes()


def test_produce_camera_honors_the_explicit_light_wood_background(tmp_path: Path) -> None:
    """The CLI and Python select the same light wood without changing paper framing."""
    layout = LayoutConfig.produce()
    default_wood = ReceiptGenerator(ReceiptConfig(layout=layout, photo=PhotoConfig())).generate(
        seed=22
    )
    light_wood = ReceiptGenerator(
        ReceiptConfig(layout=layout, photo=PhotoConfig(background="light-wood"))
    ).generate(seed=22)
    assert default_wood.data == light_wood.data
    width, height = light_wood.image.size
    assert default_wood.image.size == (width, height)
    paper_center = (width // 2, height // 4, width // 2 + 12, 3 * height // 4)
    assert default_wood.image.crop(paper_center).tobytes() == (
        light_wood.image.crop(paper_center).tobytes()
    )
    assert default_wood.image.getpixel((0, 0)) != light_wood.image.getpixel((0, 0))

    output = tmp_path / "light-wood.png"
    assert (
        main(
            ["--layout", "produce", "--seed", "22", "--background", "light-wood", "-o", str(output)]
        )
        == 0
    )
    with Image.open(output) as cli_image:
        assert cli_image.tobytes() == light_wood.image.tobytes()


def test_produce_cli_pins_a_profile_and_writes_metadata(tmp_path: Path) -> None:
    """Produce uses its profile pipeline even without the semantic flag."""
    output = tmp_path / "produce.png"
    assert (
        main(
            [
                "--layout",
                "produce",
                "--profile",
                "cedar-row-market",
                "--seed",
                "22",
                "--no-photo",
                "--no-noise",
                "--no-rotation",
                "--json",
                "--quiet",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    sidecar = json.loads(output.with_suffix(".json").read_text(encoding="utf-8"))
    assert sidecar["image"] == output.name
    assert sidecar["layout"]["preset"] == "produce"
    assert sidecar["produce"]["profile_id"] == "cedar-row-market"
    assert any(item.get("weight_unit") == "lb" for item in sidecar["items"])
    assert any(item["category"] == "staple" for item in sidecar["items"])


def test_produce_rejects_unknown_profile_and_untagged_catalogue(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Incompatible content overrides fail clearly before a receipt is written."""
    with pytest.raises(SystemExit) as error:
        main(["--layout", "produce", "--profile", "unknown"])
    assert error.value.code == 2
    assert "no merchant profile named 'unknown' for produce" in capsys.readouterr().err

    config = ReceiptConfig(layout=LayoutConfig.produce(), semantic=SemanticConfig(enabled=True))
    with pytest.raises(ValueError, match="categorized merchant profiles"):
        ReceiptGenerator(config, catalog=Catalog(products=("Apples",), stores=("Market",)))
