"""Command-line interface for generating flat receipt documents."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from . import __version__
from .config import (
    DEFAULT_FAST_FOOD_VARIATIONS,
    FAST_FOOD_FONTS,
    FAST_FOOD_VARIATIONS,
    CameraConfig,
    CameraNoiseConfig,
    FastFoodConfig,
    NoiseConfig,
    ReceiptConfig,
    RotationConfig,
    SemanticConfig,
)
from .data.catalog import FontBook
from .data.fonts import font_choices
from .generator import GeneratedReceipt, ReceiptGenerator
from .layout import LayoutConfig, LayoutPreset

_SUFFIX_FORMATS = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".pdf": "pdf"}
_EXTENSIONS = {"png": "png", "jpeg": "jpg", "pdf": "pdf"}


def _positive_int(value: str) -> int:
    """Parse a positive integer."""
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"{value!r} is not an integer") from exc
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def _probability(value: str) -> float:
    """Parse a probability between zero and one."""
    try:
        probability = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"{value!r} is not a number") from exc
    if not 0 <= probability <= 1:
        raise argparse.ArgumentTypeError("must be between 0 and 1")
    return probability


def _item_range(value: str) -> tuple[int, int]:
    """Parse a fixed count or an inclusive item-count range."""
    lower, separator, upper = value.partition("-")
    minimum = _positive_int(lower)
    maximum = _positive_int(upper) if separator else minimum
    if maximum < minimum:
        raise argparse.ArgumentTypeError("item count range must be in ascending order")
    return minimum, maximum


def _build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser from the supported layout registry."""
    parser = argparse.ArgumentParser(
        prog="receiptgen",
        description="Generate English receipt document images.",
    )
    parser.add_argument("-o", "--out", type=Path, default=Path("output"))
    parser.add_argument("-n", "--count", type=_positive_int, default=1)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument(
        "--layout", choices=("random", *(preset.value for preset in LayoutPreset)), default="random"
    )
    parser.add_argument("--width", type=_positive_int, default=None)
    parser.add_argument("--items", type=_item_range, metavar="N|MIN-MAX")
    parser.add_argument("--shuffle-sections", type=_probability, default=0.0)
    parser.add_argument("--noise", action=argparse.BooleanOptionalAction, default=None)
    parser.add_argument("--noise-scope", choices=("receipt", "image"), default="receipt")
    parser.add_argument("--noise-probability", type=_probability, default=0.4)
    parser.add_argument("--max-angle", type=float, default=1.5)
    parser.add_argument("--perspective-probability", type=_probability, default=0.35)
    parser.add_argument("--background", action=argparse.BooleanOptionalAction, default=None)
    parser.add_argument("--camera-noise", action=argparse.BooleanOptionalAction, default=None)
    parser.add_argument("--camera-noise-strength", type=float, default=0.02)
    parser.add_argument("--fast-food-font", choices=FAST_FOOD_FONTS)
    parser.add_argument("--vary-fast-food", nargs="+", choices=FAST_FOOD_VARIATIONS)
    parser.add_argument("--no-fast-food-variation", action="store_true")
    for family in ("restaurant", "produce", "infinite"):
        choices = (*font_choices(LayoutPreset(family)), "auto")
        parser.add_argument(f"--{family}-font", choices=choices)
    parser.add_argument("--table-service-font", type=Path)
    parser.add_argument("--font", type=Path, help="override the font with a TrueType file")
    parser.add_argument("--semantic", action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument("--profile", default=None)
    parser.add_argument("--json", dest="with_metadata", action="store_true")
    parser.add_argument("--format", choices=("png", "jpeg", "pdf"), default=None)
    parser.add_argument("-q", "--quiet", action="store_true")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def _resolve_format(
    out: Path,
    explicit: str | None,
    count: int,
    parser: argparse.ArgumentParser,
) -> tuple[str, bool]:
    """Choose the writer and whether ``out`` names one file."""
    suffix = out.suffix.lower()
    known_suffix = suffix in _SUFFIX_FORMATS
    if known_suffix and count > 1:
        parser.error("--out must be a directory when --count is greater than 1")
    if suffix and not known_suffix:
        parser.error(f"unsupported output suffix {suffix!r}; use .png, .jpg, or .pdf")
    if explicit and known_suffix and _SUFFIX_FORMATS[suffix] != explicit:
        parser.error("--format conflicts with the suffix on --out")
    if explicit:
        return explicit, known_suffix
    return (_SUFFIX_FORMATS[suffix], True) if known_suffix else ("png", False)


def _output_paths(out: Path, output_format: str, count: int, out_is_file: bool) -> list[Path]:
    """Create the output directory and return every destination path."""
    if out_is_file:
        out.parent.mkdir(parents=True, exist_ok=True)
        return [out]
    out.mkdir(parents=True, exist_ok=True)
    extension = _EXTENSIONS[output_format]
    return [out / f"receipt-{index:03d}.{extension}" for index in range(1, count + 1)]


def _report(path: Path, receipt: GeneratedReceipt) -> None:
    """Print a short summary of one generated document."""
    width, height = receipt.image.size
    effects = (
        ", ".join(
            name
            for name, enabled in (
                ("wrinkles", receipt.wrinkles),
                ("noise", receipt.noisy),
                ("rotation", receipt.rotated),
                ("wood background", receipt.background),
            )
            if enabled
        )
        or "clean"
    )
    print(
        f"{path}  {width}x{height}  {len(receipt.data.items)} items  "
        f"seed={receipt.seed}  {receipt.layout.preset.value}  {effects}"
    )


def main(argv: Sequence[str] | None = None) -> int:
    """Parse CLI options and write generated receipt files."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    preset = None if args.layout == "random" else LayoutPreset(args.layout)
    if args.profile is not None and not args.semantic and preset is not LayoutPreset.PRODUCE:
        parser.error("--profile requires --semantic or --layout produce")
    if args.no_fast_food_variation and args.vary_fast_food is not None:
        parser.error("--no-fast-food-variation cannot be combined with --vary-fast-food")
    if preset is not LayoutPreset.FAST_FOOD and any(
        (args.fast_food_font, args.vary_fast_food, args.no_fast_food_variation)
    ):
        parser.error("fast-food options require --layout fast-food")
    for family in ("restaurant", "produce", "infinite"):
        value = getattr(args, f"{family}_font")
        if value is not None and preset is not LayoutPreset(family):
            parser.error(f"--{family}-font requires --layout {family}")
    if args.table_service_font is not None and preset is not LayoutPreset.TABLE_SERVICE:
        parser.error("--table-service-font requires --layout table-service")
    if args.shuffle_sections and preset is LayoutPreset.INFINITE:
        parser.error("--shuffle-sections cannot be combined with --layout infinite")

    output_format, out_is_file = _resolve_format(args.out, args.format, args.count, parser)
    try:
        layout = LayoutConfig(
            preset=preset,
            shuffle_probability=args.shuffle_sections,
        )
        settings: dict[str, object] = {
            "layout": layout,
            "width": args.width,
            "semantic": SemanticConfig(enabled=args.semantic, profile_id=args.profile),
            "fast_food": FastFoodConfig(
                font=args.fast_food_font,
                variations=(
                    ()
                    if args.no_fast_food_variation
                    else tuple(args.vary_fast_food)
                    if args.vary_fast_food is not None
                    else DEFAULT_FAST_FOOD_VARIATIONS
                ),
            ),
        }
        if args.items is not None:
            settings["min_items"], settings["max_items"] = args.items
        if args.noise is not None:
            settings["noise"] = NoiseConfig(
                enabled=args.noise,
                scope=args.noise_scope,
                probability=args.noise_probability,
            )
        if args.max_angle != 1.5 or args.perspective_probability != 0.35:
            noise = settings.get("noise", NoiseConfig())
            settings["noise"] = noise.model_copy(
                update={
                    "rotation": RotationConfig(
                        enabled=True,
                        max_angle=args.max_angle,
                        perspective_probability=args.perspective_probability,
                    )
                }
            )
        if args.background is not None:
            camera_noise = args.camera_noise if args.camera_noise is not None else False
            settings["camera"] = CameraConfig(
                enabled=args.background,
                noise=CameraNoiseConfig(
                    enabled=camera_noise,
                    strength=args.camera_noise_strength,
                ),
            )
        elif args.camera_noise:
            parser.error("--camera-noise requires --background")
        if args.restaurant_font is not None:
            settings["restaurant_font"] = args.restaurant_font
        if args.produce_font is not None:
            settings["produce_font"] = args.produce_font
        if args.infinite_font is not None:
            settings["infinite_font"] = args.infinite_font
        if args.table_service_font is not None:
            settings["table_service_font"] = args.table_service_font
        config = ReceiptConfig(**settings)
        custom_fonts = FontBook(paths=(args.font,)) if args.font is not None else None
        generator = ReceiptGenerator(config=config, seed=args.seed, fonts=custom_fonts)
    except (ValueError, FileNotFoundError) as exc:
        parser.error(str(exc))

    for path in _output_paths(args.out, output_format, args.count, out_is_file):
        try:
            receipt = generator.generate()
        except (ValueError, FileNotFoundError) as exc:
            parser.error(str(exc))
        receipt.save(path, format=output_format)
        if args.with_metadata:
            receipt.save_metadata(path)
        if not args.quiet:
            _report(path, receipt)
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
