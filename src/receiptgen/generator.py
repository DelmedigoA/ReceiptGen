"""Public API for seeded receipt generation."""

from __future__ import annotations

import random
import secrets
from functools import partial
from pathlib import Path

from .config import ReceiptConfig
from .data.catalog import Catalog, FontBook
from .data.fonts import select_font
from .data.resources import resource_dir
from .layout import InfiniteLayout, Layout, LayoutPreset
from .layouts.infinite import render_infinite
from .models import GeneratedReceipt
from .receipt import Receipt
from .rendering.background import apply_wood_background
from .rendering.fast_food_art import decorate_fast_food_print
from .rendering.noise import apply_camera_noise, apply_noise
from .rendering.rotation import apply_rotation
from .rendering.wrinkles import apply_wrinkles

_MAX_SEED = 2**32 - 1
_NOISE_SEED_MASK = 0xD3634A3
_ROTATION_SEED_MASK = 0x9E3779B1
_WRINKLES_SEED_MASK = 0xA42C57D1

_FAST_FOOD_FONT_FILES = {
    "share-tech-mono": "fast_food/fonts/ShareTechMono-Regular.ttf",
    "till-check-mono": "restaurant/fonts/TillCheckMono-Regular.ttf",
    "till-mono": "fast_food/fonts/TillMono-Regular.ttf",
    "ibm-plex-mono": "fast_food/fonts/IBMPlexMono-Regular.ttf",
    "courier": "fonts/cour.ttf",
    "noto-sans-mono": "fast_food/fonts/NotoSansMono[wdth,wght].ttf",
}
_FAST_FOOD_FONT_CANDIDATES = (
    "share-tech-mono",
    "till-check-mono",
    "till-mono",
    "ibm-plex-mono",
)
_TILL_CHECK_MONO = "restaurant/fonts/TillCheckMono-Regular.ttf"
_SHARE_TECH_MONO = "fast_food/fonts/ShareTechMono-Regular.ttf"
_TILL_MONO = "fast_food/fonts/TillMono-Regular.ttf"

_CATALOGS = {
    LayoutPreset.FAST_FOOD: "english/fast_food",
    LayoutPreset.RESTAURANT: "english/restaurant",
    LayoutPreset.SETTLED_TICKET: "english/restaurant",
    LayoutPreset.CAFE: "english/cafe",
    LayoutPreset.COMALITO: "english/restaurant",
    LayoutPreset.TABLE_SERVICE: "english/restaurant",
    LayoutPreset.RESTAURANT_CHECK: "english/restaurant_check",
    LayoutPreset.RETAIL: "english/retail",
    LayoutPreset.KIOSK: "english/fast_food",
    LayoutPreset.BBQ: "english/restaurant",
    LayoutPreset.WAREHOUSE: "english",
}
_NO_CATALOG = frozenset(
    {
        LayoutPreset.SPLIT_SEAT,
        LayoutPreset.GROCERY_VAT,
        LayoutPreset.CAFE_NOTE,
        LayoutPreset.CLOSED_BILL,
        LayoutPreset.TEA_BAR,
        LayoutPreset.CANTEEN_UK,
        LayoutPreset.BIG_BOX,
        LayoutPreset.PRODUCE,
        LayoutPreset.FUEL,
        LayoutPreset.PHARMACY,
        LayoutPreset.INFINITE,
    }
)
_DEFAULT_FONTS = {
    LayoutPreset.FAST_FOOD: _SHARE_TECH_MONO,
    LayoutPreset.RESTAURANT: _TILL_CHECK_MONO,
    LayoutPreset.SETTLED_TICKET: _TILL_CHECK_MONO,
    LayoutPreset.SPLIT_SEAT: _TILL_CHECK_MONO,
    LayoutPreset.GROCERY_VAT: _SHARE_TECH_MONO,
    LayoutPreset.CAFE_NOTE: _TILL_CHECK_MONO,
    LayoutPreset.CLOSED_BILL: _TILL_CHECK_MONO,
    LayoutPreset.CAFE: _SHARE_TECH_MONO,
    LayoutPreset.TEA_BAR: _TILL_CHECK_MONO,
    LayoutPreset.COMALITO: _TILL_CHECK_MONO,
    LayoutPreset.TABLE_SERVICE: _TILL_CHECK_MONO,
    LayoutPreset.RESTAURANT_CHECK: _TILL_CHECK_MONO,
    LayoutPreset.RETAIL: _SHARE_TECH_MONO,
    LayoutPreset.CANTEEN_UK: _TILL_CHECK_MONO,
    LayoutPreset.BIG_BOX: _TILL_CHECK_MONO,
    LayoutPreset.KIOSK: _TILL_MONO,
    LayoutPreset.PRODUCE: _SHARE_TECH_MONO,
    LayoutPreset.BBQ: "fonts/cour.ttf",
    LayoutPreset.FUEL: _SHARE_TECH_MONO,
    LayoutPreset.PHARMACY: _SHARE_TECH_MONO,
    LayoutPreset.WAREHOUSE: _TILL_MONO,
}


class ReceiptGenerator:
    """Generate reproducible receipt images from one settings object."""

    config: ReceiptConfig
    _fonts: FontBook
    _catalog_override: Catalog | None
    _custom_fonts: bool
    _base_seed: int
    _counter: int

    def __init__(
        self,
        config: ReceiptConfig | None = None,
        *,
        seed: int | None = None,
        catalog: Catalog | None = None,
        fonts: FontBook | None = None,
    ) -> None:
        """Store settings and optional replacement catalogues and fonts."""
        self.config = config or ReceiptConfig()
        if (
            self.config.layout.preset is LayoutPreset.PRODUCE
            and self.config.semantic is not None
            and self.config.semantic.enabled
            and catalog is not None
        ):
            raise ValueError("produce requires categorized merchant profiles, not a name catalogue")
        self._catalog_override = catalog
        self._custom_fonts = fonts is not None
        self._fonts = fonts or FontBook.load()
        self._base_seed = secrets.randbelow(_MAX_SEED + 1) if seed is None else seed
        self._counter = 0

    def sample_layout(self, seed: int | None = None) -> Layout:
        """Sample one reusable layout without generating receipt data."""
        rng = random.Random(seed if seed is not None else secrets.randbelow(_MAX_SEED + 1))
        return self.config.sample_layout(rng)

    def generate(
        self, seed: int | None = None, *, layout: Layout | None = None
    ) -> GeneratedReceipt:
        """Generate the image, structured data, concrete layout, and seed."""
        if seed is None:
            seed = self._base_seed + self._counter
            self._counter += 1
        rng = random.Random(seed)
        layout = layout or self.config.sample_layout(rng)
        config = self._config_for_layout(layout)

        if layout.preset is LayoutPreset.INFINITE:
            if self.config.layout.preset is not LayoutPreset.INFINITE or not isinstance(
                layout, InfiniteLayout
            ):
                raise ValueError(
                    "an infinite layout and infinite configuration are required together"
                )
            return self._generate_infinite(config, layout, seed)
        if self.config.layout.preset not in (None, layout.preset):
            raise ValueError("the supplied layout must match the generator configuration")

        catalog = self._catalog_for(layout.preset, config)
        font_path = self._font_for(layout.preset, config, seed)
        receipt = Receipt(
            config,
            catalog,
            rng,
            layout=layout,
            font_path=font_path,
            barcode_font_path=self._fonts.barcode_font,
            seed=seed,
            variation_seed=seed,
        )
        data = receipt.render()
        image = receipt.image

        fast_food_decorator = None
        camera_enabled = config.camera.enabled or config.background
        if layout.preset is LayoutPreset.FAST_FOOD:
            fast_food_decorator = partial(
                decorate_fast_food_print,
                font_path=font_path,
                seed=seed,
                back_print=config.fast_food.back_print,
                edge_print=config.fast_food.edge_print,
            )
            if not camera_enabled:
                image = fast_food_decorator(image)
        if config.noise.enabled and config.noise.wrinkles.enabled:
            image = apply_wrinkles(image, seed=seed ^ _WRINKLES_SEED_MASK)

        noise_seed = config.noise.seed if config.noise.seed is not None else seed ^ _NOISE_SEED_MASK
        if config.noise.enabled:
            image = apply_noise(image, config.noise, seed=noise_seed)
        rotation_seed = (
            config.noise.rotation.seed
            if config.noise.rotation.seed is not None
            else seed ^ _ROTATION_SEED_MASK
        )
        if config.noise.enabled and config.noise.rotation.enabled:
            image = apply_rotation(image, config.noise.rotation, seed=rotation_seed)
        if camera_enabled:
            image = apply_wood_background(image, seed=seed, decorate=fast_food_decorator)
            if config.camera.noise.enabled:
                camera_seed = (
                    config.camera.noise.seed
                    if config.camera.noise.seed is not None
                    else seed ^ _NOISE_SEED_MASK
                )
                image = apply_camera_noise(
                    image, strength=config.camera.noise.strength, seed=camera_seed
                )

        return GeneratedReceipt(
            image=image,
            data=data,
            seed=seed,
            layout=layout,
            noisy=config.noise.enabled,
            rotated=config.noise.enabled and config.noise.rotation.enabled,
            wrinkles=config.noise.enabled and config.noise.wrinkles.enabled,
            background=camera_enabled,
            settings=(
                config
                if any(
                    (
                        config.restaurant_font,
                        config.produce_font,
                        config.infinite_font,
                        config.fast_food.font,
                    )
                )
                else None
            ),
        )

    def _config_for_layout(self, layout: Layout) -> ReceiptConfig:
        """Apply family defaults after the random sampler chooses a family."""
        if self.config.layout.preset is not None or layout.preset is LayoutPreset.INFINITE:
            return self.config
        values = {
            name: getattr(self.config, name)
            for name in self.config.model_fields_set
            if name != "layout"
        }
        family_layout = self.config.layout.model_copy(update={"preset": layout.preset})
        return ReceiptConfig(layout=family_layout, **values)

    def _catalog_for(self, preset: LayoutPreset, config: ReceiptConfig) -> Catalog | None:
        """Return the matching English catalogue, or reject one that is unused."""
        if preset in _NO_CATALOG:
            if self._catalog_override is not None:
                raise ValueError(f"{preset.value} uses its own transaction data")
            return None
        if self._catalog_override is not None:
            return self._catalog_override
        resource = _CATALOGS[preset]
        return Catalog.load(resource, max_product_name_length=config.max_product_name_length)

    def _font_for(self, preset: LayoutPreset, config: ReceiptConfig, seed: int) -> Path:
        """Choose an English family font from its seeded palette."""
        family_font = config.fast_food.font if preset is LayoutPreset.FAST_FOOD else None
        if family_font is not None and family_font != "auto":
            return resource_dir("english") / _FAST_FOOD_FONT_FILES[family_font]
        if preset is LayoutPreset.FAST_FOOD and family_font in (None, "auto"):
            name = random.Random(f"{seed}:fast-food:font").choice(_FAST_FOOD_FONT_CANDIDATES)
            if not self._custom_fonts:
                return resource_dir("english") / _FAST_FOOD_FONT_FILES[name]
        selector = {
            LayoutPreset.RESTAURANT: config.restaurant_font,
            LayoutPreset.PRODUCE: config.produce_font,
        }.get(preset)
        if selector is not None:
            selected = select_font(preset, selector, seed)
            if selected is not None:
                return selected
        if self._custom_fonts:
            return self._fonts.choose(random.Random(f"{seed}:{preset.value}:font"))
        if preset is LayoutPreset.TABLE_SERVICE and config.table_service_font is not None:
            return config.table_service_font
        return resource_dir("english") / _DEFAULT_FONTS[preset]

    def _generate_infinite(
        self, config: ReceiptConfig, layout: InfiniteLayout, seed: int
    ) -> GeneratedReceipt:
        """Render an English infinite receipt and apply optional print effects."""
        layout = InfiniteLayout.model_validate(layout.model_dump())
        font_path = select_font(layout.preset, config.infinite_font, seed)
        data, image = render_infinite(
            config,
            layout,
            seed,
            fonts=self._fonts if self._custom_fonts else None,
            font_path=font_path,
        )
        if config.noise.enabled and config.noise.wrinkles.enabled:
            image = apply_wrinkles(image, seed=seed ^ _WRINKLES_SEED_MASK)
        noisy = config.noise.enabled
        rotated = noisy and config.noise.rotation.enabled
        if noisy:
            noise_seed = (
                config.noise.seed if config.noise.seed is not None else seed ^ _NOISE_SEED_MASK
            )
            image = apply_noise(image, config.noise, seed=noise_seed)
        if rotated:
            rotation_seed = (
                config.noise.rotation.seed
                if config.noise.rotation.seed is not None
                else seed ^ _ROTATION_SEED_MASK
            )
            image = apply_rotation(image, config.noise.rotation, seed=rotation_seed)
        camera_enabled = config.camera.enabled or config.background
        if camera_enabled:
            image = apply_wood_background(image, seed=seed)
            if config.camera.noise.enabled:
                camera_seed = (
                    config.camera.noise.seed
                    if config.camera.noise.seed is not None
                    else seed ^ _NOISE_SEED_MASK
                )
                image = apply_camera_noise(
                    image, strength=config.camera.noise.strength, seed=camera_seed
                )
        return GeneratedReceipt(
            image=image,
            data=data,
            seed=seed,
            layout=layout,
            noisy=noisy,
            rotated=rotated,
            wrinkles=config.noise.enabled and config.noise.wrinkles.enabled,
            background=camera_enabled,
            settings=config,
        )


def generate_receipt(
    config: ReceiptConfig | None = None,
    *,
    seed: int | None = None,
    layout: Layout | None = None,
    catalog: Catalog | None = None,
    fonts: FontBook | None = None,
) -> GeneratedReceipt:
    """Generate one receipt without retaining a generator instance."""
    return ReceiptGenerator(config, seed=seed, catalog=catalog, fonts=fonts).generate(layout=layout)
