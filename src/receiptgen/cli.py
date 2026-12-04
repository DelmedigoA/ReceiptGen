"""Command-line interface for generating synthetic receipts."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from . import __version__
from .catalog import FontBook
from .config import (
    FAST_FOOD_FONTS,
    FAST_FOOD_VARIATIONS,
    FastFoodConfig,
    NoiseConfig,
    PhotoConfig,
    ReceiptConfig,
    RotationConfig,
    SemanticConfig,
)
from .generator import GeneratedReceipt, ReceiptGenerator
from .layout import BILINGUAL_RECEIPT_PRESETS, CAMERA_PRESETS, LayoutConfig

_SUFFIX_FORMATS = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".pdf": "pdf"}
_EXTENSIONS = {"png": "png", "jpeg": "jpg", "pdf": "pdf"}


def _positive_int(value: str) -> int:
    """Argparse type that rejects zero and negative numbers."""
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"{value!r} is not an integer") from exc
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def _probability(value: str) -> float:
    """Argparse type that accepts a probability in the closed range [0, 1]."""
    try:
        probability = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"{value!r} is not a number") from exc
    if not 0.0 <= probability <= 1.0:
        raise argparse.ArgumentTypeError("must be between 0 and 1")
    return probability


def _item_range(value: str) -> tuple[int, int]:
    """Parse a fixed count or an inclusive range of counts."""
    lower, separator, upper = value.partition("-")
    minimum = _positive_int(lower)
    maximum = _positive_int(upper) if separator else minimum
    if maximum < minimum:
        raise argparse.ArgumentTypeError("item count range must be in ascending order")
    return minimum, maximum


def _angle(value: str) -> float:
    """Argparse type for a rotation angle in degrees."""
    try:
        angle = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"{value!r} is not a number") from exc
    if not 0.0 <= angle <= 15.0:
        raise argparse.ArgumentTypeError("must be between 0 and 15 degrees")
    return angle


def _build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser with all supported options."""
    parser = argparse.ArgumentParser(
        prog="receiptgen",
        description="Generate realistic synthetic supermarket and thermal receipts.",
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
        help="exact image width override (default: sampled from the layout)",
    )
    parser.add_argument(
        "--layout",
        choices=(
            "random",
            "classic",
            "legacy",
            "thermal",
            "canteen-uk",
            "canteen-uk-hebrew",
            "fast-food",
            "fast-food-hebrew",
            "restaurant",
            "settled-ticket",
            "split-seat",
            "grocery-vat",
            "cafe-note",
            "closed-bill",
            "cafe",
            "tea-bar",
            "comalito",
            "table-service",
            "restaurant-check",
            "restaurant-check-hebrew",
            "retail",
            "big-box",
            "big-box-hebrew",
            "produce",
            "infinite",
            "kiosk",
            "kiosk-hebrew",
        ),
        default="random",
        help="receipt layout; opt-in layouts use their own locale defaults",
    )
    parser.add_argument(
        "--language",
        choices=("english", "hebrew"),
        default=None,
        help=(
            "pin the language for a bilingual receipt layout "
            "(default: English except infinite, which is seed-selected per receipt)"
        ),
    )
    font_group = parser.add_mutually_exclusive_group()
    font_group.add_argument(
        "--font", type=Path, help="body font file for a bilingual receipt layout"
    )
    font_group.add_argument(
        "--settled-ticket-font", type=Path, help="font file for the settled-ticket layout"
    )
    parser.add_argument(
        "--table-service-font",
        type=Path,
        help="explicit font file for a table-service receipt (default: Gisha Bold)",
    )
    parser.add_argument(
        "--shuffle-sections",
        type=_probability,
        default=0.0,
        help="probability of shuffling section order (default: 0.0)",
    )
    parser.add_argument(
        "--noise",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="apply scanner noise (default: enabled, except for paid restaurant checks)",
    )
    parser.add_argument(
        "--noise-scope",
        choices=("receipt", "image"),
        default="receipt",
        help="apply noise to the receipt or the complete image",
    )
    parser.add_argument(
        "--noise-probability",
        type=_probability,
        default=0.4,
        help="probability of the four ink-noise effects (default: 0.4)",
    )
    parser.add_argument(
        "--rotation",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="apply 2D/3D page rotation (default: enabled)",
    )
    parser.add_argument(
        "--photo",
        action=argparse.BooleanOptionalAction,
        default=None,
        help=(
            "apply the camera pass to fast-food, settled-ticket, or closed-bill "
            "(default: enabled for fast-food only)"
        ),
    )
    parser.add_argument(
        "--background",
        choices=("light-wood",),
        help=(
            "enable the bundled light-wood tabletop for fast-food, settled-ticket, or closed-bill"
        ),
    )
    parser.add_argument(
        "--items",
        type=_item_range,
        metavar="N|MIN-MAX",
        help="fixed item count or inclusive seeded range (default: preset)",
    )
    parser.add_argument(
        "--fast-food-font",
        choices=FAST_FOOD_FONTS,
        help="fast-food face; auto keeps its sampler and diverse opts into the expanded pool",
    )
    for family in ("thermal", "restaurant", "produce", "infinite"):
        parser.add_argument(
            f"--{family}-font",
            choices=(
                "auto",
                "share-tech-mono",
                "till-check-mono",
                "till-mono",
                "ibm-plex-mono",
                "noto-sans-mono",
            ),
            help=f"{family} typeface; use auto for seed-based sampling (default: unchanged)",
        )
    parser.add_argument(
        "--vary-fast-food",
        nargs="+",
        choices=FAST_FOOD_VARIATIONS,
        metavar="COMPONENT",
        default=None,
        help="vary fast-food components: " + ", ".join(FAST_FOOD_VARIATIONS),
    )
    parser.add_argument(
        "--no-fast-food-variation",
        action="store_true",
        help="turn off fast-food component variations",
    )
    parser.add_argument(
        "--stickers",
        choices=("on", "off", "auto"),
        help="fast-food order-seal stickers (default: on)",
    )
    parser.add_argument(
        "--edge-print",
        choices=("on", "off", "auto"),
        help="fast-food yellow edge legend (default: on)",
    )
    parser.add_argument(
        "--max-angle",
        type=_angle,
        default=1.5,
        help="maximum in-plane rotation in degrees (default: 1.5)",
    )
    parser.add_argument(
        "--perspective-probability",
        type=_probability,
        default=0.35,
        help="chance of a 3D perspective tilt (default: 0.35)",
    )
    parser.add_argument(
        "--semantic",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="use a validated merchant profile (always on for the produce layout)",
    )
    parser.add_argument(
        "--profile",
        default=None,
        help="merchant profile id for --semantic or produce (default: chosen from the seed)",
    )
    parser.add_argument(
        "--json",
        dest="with_metadata",
        action="store_true",
        help="write a JSON sidecar with each receipt's values",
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
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def _resolve_format(
    out: Path,
    explicit: str | None,
    count: int,
    parser: argparse.ArgumentParser,
) -> tuple[str, bool]:
    """Return the output format and whether ``out`` is a file path."""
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
    if known_suffix:
        return _SUFFIX_FORMATS[suffix], True
    return "png", False


def _output_paths(
    out: Path,
    *,
    output_format: str,
    count: int,
    out_is_file: bool,
) -> list[Path]:
    """Resolve every destination path before generation starts."""
    if out_is_file:
        out.parent.mkdir(parents=True, exist_ok=True)
        return [out]

    out.mkdir(parents=True, exist_ok=True)
    extension = _EXTENSIONS[output_format]
    return [out / f"receipt-{index:03d}.{extension}" for index in range(1, count + 1)]


def _report(path: Path, receipt: GeneratedReceipt) -> None:
    """Print one line describing a written receipt."""
    width, height = receipt.image.size
    mode = "photo" if receipt.photo else "noisy" if receipt.noisy else "clean"
    print(
        f"{path}  {width}x{height}  {len(receipt.data.items)} items  "
        f"seed={receipt.seed}  {receipt.layout.preset.value}  {mode}"
    )


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command-line interface and return a process exit code."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    fast_food_layout = args.layout in ("fast-food", "fast-food-hebrew")
    infinite_layout = args.layout == "infinite"
    bilingual_layout = args.layout in BILINGUAL_RECEIPT_PRESETS or args.layout == "retail"
    table_service_layout = args.layout == "table-service"
    language_layout = (
        bilingual_layout
        or table_service_layout
        or args.layout
        in {
            "big-box",
            "big-box-hebrew",
            "kiosk",
            "kiosk-hebrew",
            "canteen-uk",
            "canteen-uk-hebrew",
            "restaurant-check",
            "restaurant-check-hebrew",
            "comalito",
            "tea-bar",
        }
    )
    if args.language is not None and not (infinite_layout or language_layout):
        parser.error("--language requires infinite or a bilingual receipt layout")
    if args.font is not None and not bilingual_layout:
        parser.error("--font requires a bilingual receipt layout")
    if args.settled_ticket_font is not None and args.layout != "settled-ticket":
        parser.error("--settled-ticket-font requires --layout settled-ticket")
    if args.table_service_font is not None and not table_service_layout:
        parser.error("--table-service-font requires --layout table-service")
    if infinite_layout and args.shuffle_sections:
        parser.error("--shuffle-sections cannot be combined with --layout infinite")
    if args.layout not in CAMERA_PRESETS:
        if args.background is not None:
            parser.error("--background requires a fast-food layout, settled-ticket, or closed-bill")
        if args.photo is True:
            parser.error("--photo requires a fast-food layout, settled-ticket, or closed-bill")
    if infinite_layout and args.profile is not None:
        parser.error("--profile cannot be combined with --layout infinite")
    if not fast_food_layout and any(
        (
            args.fast_food_font,
            args.stickers,
            args.edge_print,
            args.vary_fast_food is not None,
            args.no_fast_food_variation,
        )
    ):
        parser.error(
            "--fast-food-font, --stickers, --edge-print, --vary-fast-food, and "
            "--no-fast-food-variation require a fast-food layout"
        )
    family_font = {
        "thermal": args.thermal_font,
        "restaurant": args.restaurant_font,
        "produce": args.produce_font,
        "infinite": args.infinite_font,
    }
    if any(value is not None and name != args.layout for name, value in family_font.items()):
        parser.error("each --<layout>-font option requires its matching --layout")
    if (
        args.layout == "infinite"
        and args.infinite_font not in (None, "auto")
        and args.language != "english"
    ):
        parser.error("an explicit --infinite-font requires --language english")
    if args.profile is not None and not args.semantic and args.layout != "produce":
        parser.error("--profile requires --semantic or --layout produce")
    output_format, out_is_file = _resolve_format(args.out, args.format, args.count, parser)

    try:
        noise = (
            NoiseConfig(
                enabled=args.noise, probability=args.noise_probability, scope=args.noise_scope
            )
            if args.noise is not None
            else None
        )
        rotation = (
            RotationConfig(
                enabled=args.rotation,
                max_angle=args.max_angle,
                perspective_probability=args.perspective_probability,
            )
            if args.rotation is not None
            else None
        )
        layout = {
            "random": LayoutConfig(),
            "classic": LayoutConfig.classic(),
            "legacy": LayoutConfig.legacy(),
            "thermal": LayoutConfig.thermal(),
            "canteen-uk": LayoutConfig.canteen_uk(),
            "canteen-uk-hebrew": LayoutConfig.canteen_uk(),
            "fast-food": LayoutConfig.fast_food(),
            "fast-food-hebrew": LayoutConfig.fast_food_hebrew(),
            "restaurant": LayoutConfig.restaurant(),
            "settled-ticket": LayoutConfig.settled_ticket(),
            "split-seat": LayoutConfig.split_seat(),
            "grocery-vat": LayoutConfig.grocery_vat(),
            "cafe-note": LayoutConfig.cafe_note(),
            "closed-bill": LayoutConfig.closed_bill(),
            "cafe": LayoutConfig.cafe(),
            "tea-bar": LayoutConfig.tea_bar(),
            "comalito": LayoutConfig.comalito(),
            "table-service": LayoutConfig.table_service(),
            "restaurant-check": LayoutConfig.restaurant_check(),
            "restaurant-check-hebrew": LayoutConfig.restaurant_check_hebrew(),
            "produce": LayoutConfig.produce(),
            "infinite": LayoutConfig.infinite(language=args.language),
            "retail": LayoutConfig.retail(),
            "big-box": LayoutConfig.big_box(),
            "big-box-hebrew": LayoutConfig.big_box(),
            "kiosk": LayoutConfig.kiosk(),
            "kiosk-hebrew": LayoutConfig.kiosk_hebrew(),
        }[args.layout]
        if args.shuffle_sections:
            layout = layout.model_copy(
                update={"shuffle_probability": args.shuffle_sections},
            )
        content_settings = {}
        if args.layout == "big-box-hebrew":
            content_settings["language"] = "hebrew"
        if args.layout == "thermal":
            content_settings = {
                "language": "english",
                "faker_locale": "en_US",
                "direction": "ltr",
                "max_product_name_length": 26,
                "max_items": 12,
                "min_items": 4,
                "vat_rate": 0.0825,
            }
        if args.language is not None and language_layout:
            content_settings["language"] = args.language
        if args.layout == "table-service":
            content_settings["language"] = args.language or "english"
            content_settings["table_service_font"] = (
                str(args.table_service_font) if args.table_service_font is not None else None
            )
        if args.items is not None:
            content_settings["min_items"], content_settings["max_items"] = args.items
        if args.layout == "canteen-uk-hebrew":
            content_settings["language"] = "hebrew"
        toggles = {None: True, "on": True, "off": False, "auto": "auto"}
        fast_food = FastFoodConfig(
            font=args.fast_food_font,
            stickers=toggles[args.stickers],
            edge_print=toggles[args.edge_print],
            variations=(
                ()
                if args.no_fast_food_variation
                else tuple(args.vary_fast_food)
                if args.vary_fast_food is not None
                else FAST_FOOD_VARIATIONS
            ),
        )
        photo = None
        if args.background is not None:
            photo = PhotoConfig(enabled=args.photo is not False, background=args.background)
        elif args.photo is not None:
            photo = PhotoConfig(enabled=args.photo is not False)
        config_settings: dict[str, object] = {
            "layout": layout,
            "width": args.width,
            "photo": photo,
            "fast_food": fast_food,
            "semantic": SemanticConfig(enabled=args.semantic, profile_id=args.profile),
            **content_settings,
        }
        for key, value in (
            ("thermal_font", args.thermal_font),
            ("restaurant_font", args.restaurant_font),
            ("produce_font", args.produce_font),
            ("infinite_font", args.infinite_font),
        ):
            if value is not None:
                config_settings[key] = value
        if noise is not None:
            config_settings["noise"] = noise
        if rotation is not None:
            config_settings["rotation"] = rotation
        config = ReceiptConfig(**config_settings)  # type: ignore[arg-type]
        font = args.font or args.settled_ticket_font
        generator = ReceiptGenerator(
            config=config,
            seed=args.seed,
            fonts=FontBook(paths=(font,)) if font else None,
        )
    except (ValueError, FileNotFoundError) as exc:
        parser.error(str(exc))

    paths = _output_paths(
        args.out,
        output_format=output_format,
        count=args.count,
        out_is_file=out_is_file,
    )
    for path in paths:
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
