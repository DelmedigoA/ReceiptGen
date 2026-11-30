"""Command-line interface: generate one receipt or a batch.

Typical use::

    uv run receiptgen                          # output/receipt-001.png
    uv run receiptgen -n 20 --seed 7 --degrade  # reproducible, noisy batch
    uv run receiptgen -o demo.png --json        # one file plus metadata
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from .config import ReceiptConfig
from .generator import GeneratedReceipt, ReceiptGenerator

#: Output suffix -> Pillow format.
_SUFFIX_FORMATS = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".pdf": "pdf"}

#: Pillow format -> file extension used inside an output directory.
_EXTENSIONS = {"png": "png", "jpeg": "jpg", "pdf": "pdf"}


def _positive_int(value: str) -> int:
    """Argparse type: reject zero and negative numbers with a clear message."""
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"{value!r} is not an integer") from exc
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="receiptgen",
        description="Generate realistic synthetic Israeli receipts as images.",
    )
    parser.add_argument(
        "-o",
        "--out",
        type=Path,
        default=Path("output"),
        help="output file, or directory for a batch (default: output/)",
    )
    parser.add_argument(
        "-n",
        "--count",
        type=_positive_int,
        default=1,
        help="number of receipts to generate (default: 1)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="base seed; the same seed reproduces the same batch",
    )
    parser.add_argument(
        "--width",
        type=_positive_int,
        default=None,
        help="image width in pixels (default: 448)",
    )
    parser.add_argument(
        "--json",
        dest="with_metadata",
        action="store_true",
        help="write a JSON sidecar with the receipt's values next to each image",
    )
    parser.add_argument(
        "--degrade",
        action="store_true",
        help="apply scanner-style rotation, blur, noise, and JPEG artefacts",
    )
    parser.add_argument(
        "--format",
        choices=("png", "jpeg", "pdf"),
        default=None,
        help="output format (default: inferred from --out, else png)",
    )
    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="suppress the per-file summary",
    )
    return parser


def _resolve_format(
    out: Path,
    explicit: str | None,
    count: int,
    parser: argparse.ArgumentParser,
) -> tuple[str, bool]:
    """Return ``(format, out_is_file)`` or exit with a usage error."""
    suffix = out.suffix.lower()
    known_suffix = suffix in _SUFFIX_FORMATS

    if known_suffix and count > 1:
        parser.error("--out must be a directory when --count is greater than 1")
    if suffix and not known_suffix:
        parser.error(f"unsupported output suffix {suffix!r}; use .png, .jpg, or .pdf")

    if explicit:
        if known_suffix and _SUFFIX_FORMATS[suffix] != explicit:
            parser.error("--format conflicts with the suffix on --out")
        return explicit, known_suffix

    if known_suffix:
        return _SUFFIX_FORMATS[suffix], True
    return "png", False


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI. Returns a process exit code."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    output_format, out_is_file = _resolve_format(args.out, args.format, args.count, parser)

    try:
        config = ReceiptConfig(width=args.width) if args.width else ReceiptConfig()
        generator = ReceiptGenerator(config=config, seed=args.seed)
    except (ValueError, FileNotFoundError) as exc:
        parser.error(str(exc))

    if out_is_file:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        paths = [args.out] * args.count
    else:
        args.out.mkdir(parents=True, exist_ok=True)
        extension = _EXTENSIONS[output_format]
        paths = [
            args.out / f"receipt-{index:03d}.{extension}" for index in range(1, args.count + 1)
        ]

    for path in paths:
        receipt = generator.generate()
        if args.degrade:
            receipt = receipt.degraded()
        receipt.save(path, format=output_format)
        if args.with_metadata:
            receipt.save_metadata(path)
        if not args.quiet:
            _report(path, receipt)

    return 0


def _report(path: Path, receipt: GeneratedReceipt) -> None:
    """Print one line describing what was written."""
    width, height = receipt.image.size
    print(f"{path}  {width}x{height}  {len(receipt.data.items)} items  seed={receipt.seed}")


if __name__ == "__main__":  # pragma: no cover - covered through __main__.py
    sys.exit(main())
