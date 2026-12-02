"""Generate varied synthetic receipts using the installed ReceiptGen SDK."""

from __future__ import annotations

import argparse
import json
import secrets
from pathlib import Path
from random import Random

from receiptgen import (
    FastFoodConfig,
    LayoutConfig,
    LayoutPreset,
    NoiseConfig,
    PhotoConfig,
    ReceiptConfig,
    RotationConfig,
    __version__,
    generate_receipt,
)

LAYOUTS = {
    LayoutPreset.LEGACY: LayoutConfig.legacy,
    LayoutPreset.CLASSIC: LayoutConfig.classic,
    LayoutPreset.THERMAL: LayoutConfig.thermal,
    LayoutPreset.FAST_FOOD: LayoutConfig.fast_food,
    LayoutPreset.RESTAURANT: LayoutConfig.restaurant,
}
ITEM_RANGES = {
    LayoutPreset.LEGACY: (1, 8),
    LayoutPreset.CLASSIC: (1, 8),
    LayoutPreset.THERMAL: (4, 12),
    LayoutPreset.FAST_FOOD: (3, 12),
    LayoutPreset.RESTAURANT: (2, 8),
}
CAPTURE_MODES = ("photo", "scan", "flat")
DEFAULT_CAPTURE_MODES = ("scan", "flat")


def auto_config(
    seed: int,
    *,
    family: LayoutPreset | None = None,
    capture: str | None = None,
) -> ReceiptConfig:
    """Sample reproducible content and appearance settings for one receipt."""
    family = family or Random(f"{seed}:family").choice(tuple(LAYOUTS))
    if capture is None:
        capture_rng = Random(f"{seed}:capture")
        capture = capture_rng.choice(CAPTURE_MODES)
        if capture == "photo":
            capture = capture_rng.choice(DEFAULT_CAPTURE_MODES)
    if capture == "photo" and family is not LayoutPreset.FAST_FOOD:
        raise ValueError("photo capture requires the fast-food family")
    photographed = capture == "photo"
    scanned = capture == "scan"
    count = Random(f"{seed}:item-count").randint(*ITEM_RANGES[family])

    camera = Random(f"{seed}:camera")
    photo = (
        PhotoConfig(
            enabled=True,
            scale=camera.uniform(1.22, 1.55),
            margin=camera.uniform(0.055, 0.18),
            bend=camera.uniform(0.12, 0.55),
            shadow=camera.uniform(0.28, 0.62),
            lighting=camera.uniform(0.06, 0.25),
            fade=camera.uniform(0.09, 0.26),
            grain=camera.uniform(0.65, 2.25),
            blur=camera.uniform(0.22, 0.60),
            jpeg_quality=camera.randint(84, 95),
        )
        if photographed
        else PhotoConfig(enabled=False)
    )

    scan = Random(f"{seed}:scanner")
    pose = Random(f"{seed}:rotation")
    content = {}
    if family is LayoutPreset.THERMAL:
        content = {
            "language": "english",
            "faker_locale": "en_US",
            "direction": "ltr",
            "max_product_name_length": 26,
            "vat_rate": 0.0825,
        }

    return ReceiptConfig(
        layout=LAYOUTS[family](),
        min_items=count,
        max_items=count,
        fast_food=FastFoodConfig(font="auto", stickers="auto", edge_print="auto")
        if family is LayoutPreset.FAST_FOOD
        else FastFoodConfig(),
        photo=photo,
        noise=NoiseConfig(
            enabled=scanned,
            scope=scan.choice(("receipt", "image")),
            probability=scan.uniform(0.10, 0.45),
            letterpress_probability=scan.uniform(0.40, 0.95),
        ),
        rotation=RotationConfig(
            enabled=scanned,
            max_angle=pose.uniform(0.45, 2.0),
            perspective_probability=pose.uniform(0.15, 0.45),
            max_perspective=pose.uniform(0.01, 0.045),
        ),
        **content,
    )


def main() -> None:
    """Generate a seeded batch and save the resolved configuration per receipt."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--count", type=int, default=1)
    parser.add_argument("--family", type=LayoutPreset, choices=tuple(LAYOUTS))
    parser.add_argument("--capture", choices=CAPTURE_MODES)
    parser.add_argument("--out", type=Path, default=Path("auto-receipts"))
    args = parser.parse_args()
    if args.count < 1 or (args.seed is not None and args.seed < 0):
        parser.error("count must be positive and seed must be nonnegative")
    if args.capture == "photo" and args.family is not LayoutPreset.FAST_FOOD:
        parser.error("--capture photo requires --family fast-food")

    base_seed = args.seed if args.seed is not None else secrets.randbits(32)
    args.out.mkdir(parents=True, exist_ok=True)
    print(f"Base seed: {base_seed}")
    for seed in range(base_seed, base_seed + args.count):
        config = auto_config(seed, family=args.family, capture=args.capture)
        receipt = generate_receipt(config, seed=seed)
        target = args.out / f"{receipt.layout.preset.value}-{seed}.jpg"
        receipt.save(target)
        receipt.save_metadata(target)
        recipe = {
            "sdk_version": __version__,
            "seed": seed,
            "config": config.model_dump(mode="json", exclude_unset=True),
        }
        target.with_suffix(".settings.json").write_text(
            json.dumps(recipe, indent=2) + "\n", encoding="utf-8"
        )
        print(f"{target} | {len(receipt.data.items)} items")


if __name__ == "__main__":
    main()
