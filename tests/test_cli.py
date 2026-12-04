"""Command-line registry, clean defaults, metadata, and explicit effects."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from receiptgen.cli import _build_parser, main
from receiptgen.layout import LayoutPreset


def test_layout_cli_choices_follow_the_registry() -> None:
    """The public layout option stays aligned with registered family IDs."""
    parser = _build_parser()
    layout_action = next(action for action in parser._actions if action.dest == "layout")
    assert layout_action.choices == ("random", *(preset.value for preset in LayoutPreset))


def test_cli_default_generates_receipt_and_metadata(tmp_path: Path) -> None:
    """A named family generates its default image and matching JSON sidecar."""
    target = tmp_path / "receipt.png"
    assert main(["--layout", "retail", "--seed", "22", "--json", "--quiet", "-o", str(target)]) == 0

    payload = json.loads(target.with_suffix(".json").read_text(encoding="utf-8"))
    assert payload["layout"]["preset"] == "retail"
    assert payload["noisy"] is False
    assert payload["rotated"] is False
    assert payload["wrinkles"] is True
    assert payload["background"] is False
    assert payload["image"] == target.name
    with Image.open(target) as image:
        assert image.mode == "L"
        assert image.size[0] == payload["layout"]["width"]


def test_cli_can_enable_document_effects(tmp_path: Path) -> None:
    """Noise and rotation stay available as explicit CLI options."""
    target = tmp_path / "effected.png"
    assert (
        main(
            [
                "--layout",
                "retail",
                "--seed",
                "22",
                "--noise",
                "--rotation",
                "--json",
                "--quiet",
                "-o",
                str(target),
            ]
        )
        == 0
    )
    payload = json.loads(target.with_suffix(".json").read_text(encoding="utf-8"))
    assert payload["noisy"] is True
    assert payload["rotated"] is True
    assert target.is_file()


def test_cli_can_disable_wrinkles_and_enable_background(tmp_path: Path) -> None:
    """The optional tabletop and paper finish have explicit CLI switches."""
    target = tmp_path / "tabletop.png"
    assert (
        main(
            [
                "--layout",
                "retail",
                "--seed",
                "22",
                "--no-wrinkles",
                "--background",
                "--json",
                "--quiet",
                "-o",
                str(target),
            ]
        )
        == 0
    )

    payload = json.loads(target.with_suffix(".json").read_text(encoding="utf-8"))
    assert payload["wrinkles"] is False
    assert payload["background"] is True
    with Image.open(target) as image:
        assert image.mode == "RGB"
        assert image.width > payload["layout"]["width"]


def test_cli_batch_uses_consecutive_seeds(tmp_path: Path) -> None:
    """A seeded batch writes the requested number of documents."""
    assert (
        main(
            ["--layout", "produce", "--count", "2", "--seed", "30", "--quiet", "-o", str(tmp_path)]
        )
        == 0
    )
    paths = sorted(tmp_path.glob("*.png"))
    assert len(paths) == 2
    assert all(path.is_file() for path in paths)
