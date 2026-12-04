"""Exercise the English settled-ticket restaurant receipt."""

from __future__ import annotations

import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest

from receiptgen import RANDOM_PRESETS, LayoutConfig, ReceiptConfig, ReceiptGenerator
from receiptgen.cli import main
from receiptgen.layout import LayoutPreset
from receiptgen.rendering.canvas import Canvas


def _config() -> ReceiptConfig:
    """Return a clean, fixed two-item settled ticket."""
    return ReceiptConfig(layout=LayoutConfig.settled_ticket(), min_items=2, max_items=2)


def test_settled_ticket_replays_and_reconciles() -> None:
    """Seeded output and printed subtotal, tax, tender, and change agree."""
    first = ReceiptGenerator(_config()).generate(seed=208)
    second = ReceiptGenerator(_config()).generate(seed=208)
    ticket = first.data.settled_ticket

    assert first.layout.preset is LayoutPreset.SETTLED_TICKET
    assert first.data.settled_ticket is not None
    assert first.image.size[0] > 0 and first.image.size[1] > 0
    assert first.data == second.data
    assert first.image.tobytes() == second.image.tobytes()
    assert first.noisy is False and first.rotated is False
    assert ticket is not None

    cent = Decimal("0.01")
    subtotal = sum((Decimal(str(item.total)) for item in first.data.items), Decimal(0))
    tax = (subtotal * Decimal(str(first.data.vat_rate))).quantize(cent, rounding=ROUND_HALF_UP)
    total = subtotal + tax
    assert Decimal(str(first.data.subtotal)) == subtotal
    assert Decimal(str(first.data.vat)) == tax
    assert Decimal(str(first.data.total)) == total
    assert Decimal(str(ticket.cash_tendered)) - total == Decimal(str(ticket.change))
    assert ticket.created_at and ticket.settled_at
    assert ticket.ticket_number >= 1


def test_settled_ticket_server_and_station_are_bold(monkeypatch: pytest.MonkeyPatch) -> None:
    """The server and station row keeps its bold emphasis."""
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
    ReceiptGenerator(_config()).generate(seed=208)
    assert len(bold_rows) >= 2
    assert all(bold_rows.values())


def test_settled_ticket_is_in_the_random_family_sampler() -> None:
    """New English families participate in default family selection."""
    assert LayoutPreset.SETTLED_TICKET in RANDOM_PRESETS
    assert LayoutConfig().preset is None


def test_settled_ticket_cli_writes_metadata(tmp_path: Path) -> None:
    """The CLI saves ticket-specific details and their matching image."""
    target = tmp_path / "settled-ticket.png"
    assert (
        main(
            [
                "--layout",
                "settled-ticket",
                "--seed",
                "208",
                "--items",
                "2",
                "--json",
                "-o",
                str(target),
            ]
        )
        == 0
    )

    metadata = json.loads(target.with_suffix(".json").read_text(encoding="utf-8"))
    assert metadata["layout"]["preset"] == "settled-ticket"
    assert metadata["settled_ticket"]["station"] >= 1
    assert metadata["settled_ticket"]["ticket_number"] >= 1
    assert metadata["settled_ticket"]["cash_tendered"] - metadata["total"] == pytest.approx(
        metadata["settled_ticket"]["change"]
    )
    assert target.is_file()
