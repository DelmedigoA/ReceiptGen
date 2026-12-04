"""Command-line behavior, output naming, and error handling."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from PIL import Image

from receiptgen import __version__
from receiptgen.cli import main


def test_single_file_output(tmp_path: Path) -> None:
    """An explicit image path produces exactly that file."""
    target = tmp_path / "receipt.png"

    assert main(["-o", str(target), "--no-noise", "--quiet"]) == 0

    assert target.is_file()
    assert target.read_bytes().startswith(b"\x89PNG")


def test_batch_uses_numbered_files(tmp_path: Path) -> None:
    """A directory destination gets numbered receipt files."""
    out = tmp_path / "batch"

    assert main(["-o", str(out), "-n", "2", "--no-noise", "--quiet"]) == 0

    assert (out / "receipt-001.png").is_file()
    assert (out / "receipt-002.png").is_file()


def test_same_seed_reproduces_the_batch(tmp_path: Path) -> None:
    """The same base seed and count produce identical files."""
    first = tmp_path / "first"
    second = tmp_path / "second"
    args = ["-n", "2", "--seed", "7", "--no-noise", "--quiet"]

    assert main(["-o", str(first), *args]) == 0
    assert main(["-o", str(second), *args]) == 0

    assert (first / "receipt-001.png").read_bytes() == (second / "receipt-001.png").read_bytes()
    assert (first / "receipt-002.png").read_bytes() == (second / "receipt-002.png").read_bytes()


def test_json_sidecar_is_written(tmp_path: Path) -> None:
    """``--json`` writes metadata next to the image."""
    target = tmp_path / "receipt.png"

    assert main(["-o", str(target), "--no-noise", "--json", "--quiet"]) == 0

    payload = json.loads((tmp_path / "receipt.json").read_text(encoding="utf-8"))
    assert payload["image"] == "receipt.png"
    assert payload["noisy"] is False
    assert payload["items"]


def test_format_selects_extension_and_encoding(tmp_path: Path) -> None:
    """An explicit format controls both file naming and encoding."""
    out = tmp_path / "jpegs"

    assert main(["-o", str(out), "--format", "jpeg", "--no-noise", "--quiet"]) == 0

    target = out / "receipt-001.jpg"
    assert target.read_bytes().startswith(b"\xff\xd8")


def test_suffix_infers_pdf(tmp_path: Path) -> None:
    """A PDF suffix is enough to select the PDF writer."""
    target = tmp_path / "receipt.pdf"

    assert main(["-o", str(target), "--no-noise", "--quiet"]) == 0

    assert target.read_bytes().startswith(b"%PDF")


def test_noise_is_enabled_by_default(tmp_path: Path) -> None:
    """The CLI follows the package default and applies scanner noise."""
    target = tmp_path / "noisy.png"

    assert main(["-o", str(target), "--quiet"]) == 0

    with Image.open(target) as image:
        assert image.mode in {"RGB", "RGBA"}


def test_version_is_printed(capsys: pytest.CaptureFixture[str]) -> None:
    """``--version`` exits successfully and prints the package version."""
    with pytest.raises(SystemExit) as exc_info:
        main(["--version"])

    assert exc_info.value.code == 0
    assert __version__ in capsys.readouterr().out


@pytest.mark.parametrize(
    "arguments",
    [
        ["-o", "{tmp}/receipt.png", "-n", "2"],
        ["-o", "{tmp}/receipt.tiff"],
        ["-o", "{tmp}/receipt.png", "--format", "pdf"],
        ["--width", "0"],
        ["--width", "100"],
        ["--noise-probability", "2"],
    ],
)
def test_invalid_arguments_exit_with_usage_error(
    arguments: list[str],
    tmp_path: Path,
) -> None:
    """Conflicting or invalid options fail before writing anything."""
    args = [argument.format(tmp=tmp_path) for argument in arguments]

    with pytest.raises(SystemExit) as exc_info:
        main(args)

    assert exc_info.value.code == 2


def test_single_output_reports_dimensions(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The default report includes the path, size, item count, seed, and mode."""
    target = tmp_path / "receipt.png"

    assert (
        main(
            [
                "-o",
                str(target),
                "--no-noise",
                "--no-rotation",
                "--layout",
                "classic",
                "--seed",
                "4",
            ]
        )
        == 0
    )

    output = capsys.readouterr().out
    assert str(target) in output
    assert "448x" in output
    assert "seed=4" in output
    assert "classic" in output
    assert "clean" in output


def test_classic_layout_option_produces_fixed_width(tmp_path: Path) -> None:
    """``--layout classic`` restores the original 448 px receipt."""
    target = tmp_path / "receipt.png"

    assert (
        main(
            [
                "-o",
                str(target),
                "--no-noise",
                "--no-rotation",
                "--layout",
                "classic",
                "--quiet",
            ]
        )
        == 0
    )

    with Image.open(target) as image:
        assert image.width == 448


def test_legacy_layout_option_uses_dataset_template(tmp_path: Path) -> None:
    """``--layout legacy`` keeps the notebook geometry range."""
    target = tmp_path / "receipt.png"

    assert (
        main(
            [
                "-o",
                str(target),
                "--no-noise",
                "--no-rotation",
                "--layout",
                "legacy",
                "--quiet",
            ]
        )
        == 0
    )

    with Image.open(target) as image:
        assert 350 <= image.width <= 400


def test_section_shuffle_option_is_accepted(tmp_path: Path) -> None:
    """A section-shuffle probability is passed through without error."""
    target = tmp_path / "receipt.png"

    assert (
        main(
            [
                "-o",
                str(target),
                "--no-noise",
                "--shuffle-sections",
                "1.0",
                "--quiet",
            ]
        )
        == 0
    )

    assert target.is_file()


def test_thermal_layout_uses_english_content_and_us_tax(tmp_path: Path) -> None:
    """``--layout thermal`` selects the English resources and 8.25% tax."""
    target = tmp_path / "thermal.png"

    assert (
        main(
            [
                "-o",
                str(target),
                "--layout",
                "thermal",
                "--no-photo",
                "--no-noise",
                "--no-rotation",
                "--seed",
                "3",
                "--json",
                "--quiet",
            ]
        )
        == 0
    )

    payload = json.loads((tmp_path / "thermal.json").read_text(encoding="utf-8"))
    assert payload["layout"]["preset"] == "thermal"
    assert payload["photo"] is False
    assert payload["vat_rate"] == 0.0825
    assert 4 <= len(payload["items"]) <= 12
    assert payload["payment_method"] in {"CASH", "VISA", "MASTERCARD", "AMEX", "DEBIT"}

    with Image.open(target) as image:
        assert image.mode == "L"
        assert 360 <= image.width <= 420


def test_thermal_photo_option_is_rejected(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """``--photo`` is only available for the fast-food layouts."""
    target = tmp_path / "thermal-photo.png"

    with pytest.raises(SystemExit) as error:
        main(
            [
                "-o",
                str(target),
                "--layout",
                "thermal",
                "--photo",
                "--no-noise",
                "--no-rotation",
                "--seed",
                "3",
                "--json",
                "--quiet",
            ]
        )

    assert error.value.code == 2
    assert "fast-food" in capsys.readouterr().err
    assert not target.exists()


def test_thermal_cli_accepts_explicit_english_font(tmp_path: Path) -> None:
    """The CLI can pin a bundled English face for a thermal receipt."""
    target = tmp_path / "thermal.png"
    assert (
        main(
            [
                "--layout",
                "thermal",
                "--thermal-font",
                "noto-sans-mono",
                "--seed",
                "19",
                "--no-noise",
                "--no-rotation",
                "--out",
                str(target),
            ]
        )
        == 0
    )
    assert target.is_file()


@pytest.mark.parametrize("photo_flags", [[], ["--no-photo"]])
def test_background_option_is_rejected_outside_fast_food(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], photo_flags: list[str]
) -> None:
    """The tabletop camera pass is unavailable for scan-first presets."""
    target = tmp_path / "light-wood.png"

    with pytest.raises(SystemExit) as error:
        main(
            [
                "-o",
                str(target),
                "--layout",
                "legacy",
                "--background",
                "light-wood",
                *photo_flags,
                "--no-noise",
                "--no-rotation",
                "--seed",
                "3",
                "--json",
                "--quiet",
            ]
        )

    assert error.value.code == 2
    assert "--background requires a fast-food layout" in capsys.readouterr().err
    assert not target.exists()
