"""Exercise the bilingual settled-ticket restaurant receipt."""

from __future__ import annotations

import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest

from receiptgen import ReceiptConfig, ReceiptGenerator
from receiptgen.canvas import Canvas
from receiptgen.cli import main
from receiptgen.config import NoiseConfig, PhotoConfig, RotationConfig
from receiptgen.layout import RANDOM_PRESETS, LayoutConfig, LayoutPreset


def _config(language: str) -> ReceiptConfig:
    """Return a clean settled-ticket receipt in the requested language."""
    return ReceiptConfig(
        layout=LayoutConfig.settled_ticket(),
        language=language,
        min_items=2,
        max_items=2,
        photo=PhotoConfig(enabled=False),
        noise=NoiseConfig(enabled=False),
        rotation=RotationConfig(enabled=False),
    )


@pytest.mark.parametrize("language", ["english", "hebrew"])
def test_settled_ticket_languages_render_reproducibly(language: str) -> None:
    """Both supported languages render the same data and pixels on replay."""
    first = ReceiptGenerator(_config(language)).generate(seed=208)
    second = ReceiptGenerator(_config(language)).generate(seed=208)

    assert first.layout.preset is LayoutPreset.SETTLED_TICKET
    assert first.data.settled_ticket is not None
    assert first.image.size[0] > 0 and first.image.size[1] > 0
    assert first.data == second.data
    assert first.image.tobytes() == second.image.tobytes()
    if language == "hebrew":
        assert any("\u0590" <= char <= "\u05ff" for char in first.data.store)
        assert any("\u0590" <= char <= "\u05ff" for char in first.data.settled_ticket.server)


def test_settled_ticket_cash_and_totals_reconcile() -> None:
    """Printed subtotal, tax, total, tender, and change agree to the cent."""
    data = ReceiptGenerator(_config("english")).generate(seed=208).data
    ticket = data.settled_ticket
    assert ticket is not None

    cent = Decimal("0.01")
    subtotal = sum((Decimal(str(item.total)) for item in data.items), Decimal(0))
    tax = (subtotal * Decimal(str(data.vat_rate))).quantize(cent, rounding=ROUND_HALF_UP)
    total = subtotal + tax

    assert Decimal(str(data.subtotal)) == subtotal
    assert Decimal(str(data.vat)) == tax
    assert Decimal(str(data.total)) == total
    assert Decimal(str(ticket.cash_tendered)) - total == Decimal(str(ticket.change))
    assert ticket.created_at and ticket.settled_at
    assert ticket.ticket_number >= 1


def test_settled_ticket_server_and_station_are_bold(monkeypatch: pytest.MonkeyPatch) -> None:
    """The server and station row keeps the bold emphasis from the reference."""
    original = Canvas.text_at
    bold_rows: dict[str, bool] = {}

    def observe_text(
        canvas: Canvas,
        text: str,
        *,
        x: int,
        font_size: int,
        fill: int | None = None,
        direction: str | None = None,
        bold: bool = False,
    ) -> None:
        if "Server:" in text or "Station:" in text:
            bold_rows[text] = bold
        original(
            canvas,
            text,
            x=x,
            font_size=font_size,
            fill=fill,
            direction=direction,
            bold=bold,
        )

    monkeypatch.setattr(Canvas, "text_at", observe_text)
    ReceiptGenerator(_config("english")).generate(seed=208)

    assert len(bold_rows) >= 2
    assert all(bold_rows.values())


def test_settled_ticket_stays_out_of_random_sampling() -> None:
    """The new family is opt-in and does not alter random preset choices."""
    assert RANDOM_PRESETS == (LayoutPreset.LEGACY, LayoutPreset.CLASSIC)
    assert LayoutPreset.SETTLED_TICKET not in RANDOM_PRESETS
    assert LayoutConfig().preset is not LayoutPreset.SETTLED_TICKET


def test_settled_ticket_cli_writes_localized_metadata(tmp_path: Path) -> None:
    """The CLI exposes the language option and saves ticket-specific details."""
    target = tmp_path / "settled-ticket.png"
    assert (
        main(
            [
                "--layout",
                "settled-ticket",
                "--language",
                "hebrew",
                "--seed",
                "208",
                "--items",
                "2",
                "--no-photo",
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

    metadata = json.loads(target.with_suffix(".json").read_text(encoding="utf-8"))
    assert metadata["layout"]["preset"] == "settled-ticket"
    assert metadata["photo"] is False
    assert metadata["settled_ticket"]["station"] >= 1
    assert metadata["settled_ticket"]["ticket_number"] >= 1
    assert metadata["settled_ticket"]["cash_tendered"] - metadata["total"] == pytest.approx(
        metadata["settled_ticket"]["change"]
    )
    assert target.is_file()
