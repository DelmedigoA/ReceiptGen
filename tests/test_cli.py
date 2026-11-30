"""End-to-end CLI behaviour."""

from __future__ import annotations

import json

import pytest
from PIL import Image

from receiptgen.cli import main


def run(*args: object) -> int:
    return main([str(arg) for arg in args])


def test_single_file_with_summary(tmp_path, capsys) -> None:
    out = tmp_path / "receipt.png"
    assert run("-o", out, "--seed", "7") == 0

    assert out.is_file()
    with Image.open(out) as image:
        assert image.format == "PNG"
        assert image.width == 448

    captured = capsys.readouterr().out
    assert "seed=7" in captured
    assert "items" in captured


def test_quiet_suppresses_summary(tmp_path, capsys) -> None:
    assert run("-o", tmp_path / "r.png", "--seed", "1", "-q") == 0
    assert capsys.readouterr().out == ""


def test_batch_into_directory(tmp_path) -> None:
    out = tmp_path / "batch"
    assert run("-o", out, "-n", "3", "--seed", "1", "-q") == 0

    names = sorted(path.name for path in out.iterdir())
    assert names == ["receipt-001.png", "receipt-002.png", "receipt-003.png"]


def test_batch_as_jpeg(tmp_path) -> None:
    out = tmp_path / "jpgs"
    assert run("-o", out, "-n", "2", "--seed", "2", "--format", "jpeg", "-q") == 0

    files = sorted(out.iterdir())
    assert [path.suffix for path in files] == [".jpg", ".jpg"]
    with Image.open(files[0]) as image:
        assert image.format == "JPEG"


def test_metadata_sidecar(tmp_path) -> None:
    out = tmp_path / "receipt.png"
    assert run("-o", out, "--seed", "3", "--json", "-q") == 0

    payload = json.loads((tmp_path / "receipt.json").read_text(encoding="utf-8"))
    assert payload["seed"] == 3
    assert payload["image"] == "receipt.png"
    assert isinstance(payload["items"], list)


def test_pdf_output(tmp_path) -> None:
    out = tmp_path / "receipt.pdf"
    assert run("-o", out, "--seed", "4", "-q") == 0
    assert out.read_bytes().startswith(b"%PDF")


def test_batch_is_reproducible(tmp_path) -> None:
    for directory in ("a", "b"):
        assert run("-o", tmp_path / directory, "-n", "2", "--seed", "42", "-q") == 0

    for name in ("receipt-001.png", "receipt-002.png"):
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()


def test_degraded_batch_is_reproducible(tmp_path) -> None:
    for directory in ("a", "b"):
        assert run("-o", tmp_path / directory, "-n", "2", "--seed", "8", "--degrade", "-q") == 0

    for name in ("receipt-001.png", "receipt-002.png"):
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()


def test_width_option(tmp_path) -> None:
    out = tmp_path / "narrow.png"
    assert run("-o", out, "--width", "260", "--seed", "1", "-q") == 0
    with Image.open(out) as image:
        assert image.width == 260


@pytest.mark.parametrize(
    "args",
    [
        ("-o", "file.png", "-n", "2"),
        ("-o", "receipt.gif"),
        ("-o", "receipt.png", "--format", "pdf"),
        ("-o", "receipt.png", "--width", "10"),
        ("-o", "receipt.png", "-n", "0"),
    ],
)
def test_usage_errors_exit(tmp_path, args) -> None:
    resolved = [tmp_path / arg if arg.endswith((".png", ".gif")) else arg for arg in args]
    with pytest.raises(SystemExit) as exc:
        run(*resolved)
    assert exc.value.code == 2


def test_output_directory_is_created(tmp_path) -> None:
    out = tmp_path / "nested" / "images"
    assert run("-o", out, "-n", "1", "--seed", "1", "-q") == 0
    assert (out / "receipt-001.png").is_file()
