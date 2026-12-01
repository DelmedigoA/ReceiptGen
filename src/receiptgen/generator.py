"""Public generation API and receipt lifecycle."""

from __future__ import annotations

import random
import secrets
from functools import partial

from .catalog import Catalog, FontBook
from .config import PhotoConfig, ReceiptConfig
from .fast_food_art import decorate_fast_food
from .layout import Layout, LayoutPreset, Section
from .models import GeneratedReceipt
from .noise import apply_noise
from .photo import _apply_photo, apply_photo
from .receipt import Receipt
from .resources import language_dir
from .rotation import apply_rotation

_MAX_SEED = 2**32 - 1
_NOISE_SEED_MASK = 0xD3634A3
_ROTATION_SEED_MASK = 0x9E3779B1
_PHOTO_SEED_MASK = 0x51ED270B
_FAST_FOOD_PHOTO = PhotoConfig(
    scale=1.32,
    margin=0.052,
    bend=0.33,
    shadow=0.38,
    lighting=0.075,
    fade=0.16,
    grain=1.0,
    blur=0.38,
    jpeg_quality=90,
)
_RESTAURANT_PHOTO = PhotoConfig(
    scale=1.42,
    margin=0.105,
    bend=0.18,
    shadow=0.45,
    lighting=0.10,
    fade=0.24,
    grain=1.1,
    blur=0.36,
    jpeg_quality=88,
)
_RETAIL_PHOTO = PhotoConfig(
    margin=0.05,
    bend=0.50,
    lighting=0.46,
    fade=0.12,
    blur=0.35,
)
_PRODUCE_PHOTO = PhotoConfig(
    scale=1.48,
    margin=0.15,
    bend=0.18,
    shadow=0.40,
    lighting=0.09,
    fade=0.11,
    grain=1.25,
    blur=0.26,
    jpeg_quality=92,
)
_FAST_FOOD_FONT_FILES = {
    "share-tech-mono": "fast_food/fonts/ShareTechMono-Regular.ttf",
    "till-check-mono": "restaurant/fonts/TillCheckMono-Regular.ttf",
    "till-mono": "fast_food/fonts/TillMono-Regular.ttf",
    "ibm-plex-mono": "fast_food/fonts/IBMPlexMono-Regular.ttf",
    "courier": "fonts/cour.ttf",
}
_FAST_FOOD_FONT_CANDIDATES = (
    "share-tech-mono",
    "till-check-mono",
    "till-mono",
    "ibm-plex-mono",
)
_HEBREW_FAST_FOOD_FONT_FILES = {
    "heebo": "fonts/Heebo-Regular.ttf",
    "heebo-medium": "fonts/Heebo-Medium.ttf",
    "heebo-bold": "fonts/Heebo-ExtraBold.ttf",
    "david": "fonts/DavidLibre-Regular.ttf",
    "arial": "fonts/arial.ttf",
    "gisha": "fonts/gisha.ttf",
    "calibri": "fonts/calibri.ttf",
    "courier": "fonts/cour.ttf",
    "alef": "fast_food/fonts/Alef-Regular.ttf",
    "assistant": "fast_food/fonts/Assistant[wght].ttf",
    "rubik": "fast_food/fonts/Rubik[wght].ttf",
    "noto-sans-hebrew": "fast_food/fonts/NotoSansHebrew[wdth,wght].ttf",
}
_HEBREW_FAST_FOOD_FONT_CANDIDATES = (
    "assistant",
    "heebo",
    "heebo-medium",
    "david",
    "arial",
    "gisha",
    "courier",
)
_HEBREW_DEFAULT_FONT = "fast_food/fonts/Assistant[wght].ttf"
_TILL_CHECK_MONO = "restaurant/fonts/TillCheckMono-Regular.ttf"


def _fast_food_toggle(value: bool | str, seed: int, feature: str) -> bool:
    """Resolve a feature without shifting any other random draws."""
    return (
        value
        if isinstance(value, bool)
        else random.Random(f"{seed}:{feature}").choice((False, True))
    )


class ReceiptGenerator:
    """Generate receipts from one fixed configuration.

    Args:
        config: Visual and content settings. Defaults randomize layout.
        seed: Base seed for calls that omit a seed. Random if omitted.
        catalog: Replacement product/store catalogue for layouts that use one.
        fonts: Replacement font palette.
    """

    config: ReceiptConfig
    _catalog: Catalog | None
    _fonts: FontBook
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
        """Store configuration and load bundled catalogues when not provided."""
        self.config = config or ReceiptConfig()
        catalog_language = self.config.language
        self._custom_fonts = fonts is not None
        preset = self.config.layout.preset
        if preset is LayoutPreset.FAST_FOOD and catalog_language == "english":
            catalog_language = "english/fast_food"
            if fonts is None:
                fonts = FontBook(
                    paths=tuple(
                        language_dir("english") / _FAST_FOOD_FONT_FILES[name]
                        for name in _FAST_FOOD_FONT_CANDIDATES
                    ),
                )
        if preset is LayoutPreset.FAST_FOOD_HEBREW and catalog_language == "hebrew":
            catalog_language = "hebrew/fast_food"
            if fonts is None:
                fonts = FontBook(
                    paths=tuple(
                        language_dir("hebrew") / _HEBREW_FAST_FOOD_FONT_FILES[name]
                        for name in _HEBREW_FAST_FOOD_FONT_CANDIDATES
                    ),
                )
        if preset is LayoutPreset.RESTAURANT and catalog_language == "english":
            catalog_language = "english/restaurant"
            if fonts is None:
                fonts = FontBook(paths=(language_dir("english") / _TILL_CHECK_MONO,))
        if preset is LayoutPreset.RETAIL:
            catalog_language = f"{catalog_language}/retail"
            if fonts is None:
                face = (
                    _FAST_FOOD_FONT_FILES["share-tech-mono"]
                    if self.config.language == "english"
                    else _HEBREW_FAST_FOOD_FONT_FILES["heebo-medium"]
                )
                fonts = FontBook(paths=(language_dir(self.config.language) / face,))
        if preset is LayoutPreset.PRODUCE:
            from .profiles import profiles_for_preset

            if catalog is not None:
                raise ValueError(
                    "produce uses categorized merchant profiles instead of a catalogue"
                )
            profiles = profiles_for_preset(preset)
            requested = self.config.semantic.profile_id if self.config.semantic else None
            if requested is not None and all(
                profile.profile_id != requested for profile in profiles
            ):
                raise ValueError(f"no merchant profile named {requested!r} for {preset.value}")
            self._catalog = None
            if fonts is None:
                fonts = FontBook(
                    paths=(language_dir("english") / _FAST_FOOD_FONT_FILES["share-tech-mono"],)
                )
        else:
            self._catalog = catalog or Catalog.load(
                catalog_language,
                max_product_name_length=self.config.max_product_name_length,
            )
        self._fonts = fonts or FontBook.load(self.config.language)
        self._base_seed = secrets.randbelow(_MAX_SEED + 1) if seed is None else seed
        self._counter = 0

    def sample_layout(self, seed: int | None = None) -> Layout:
        """Sample one reusable layout without generating a receipt."""
        rng = random.Random(seed if seed is not None else secrets.randbelow(_MAX_SEED + 1))
        return self.config.sample_layout(rng)

    def generate(
        self,
        seed: int | None = None,
        *,
        layout: Layout | None = None,
    ) -> GeneratedReceipt:
        """Generate one receipt.

        Args:
            seed: Use this seed for a reproducible receipt. Omit it to take the
                next seed from the generator's counter.
            layout: Reuse a concrete layout. Omit it to sample a new one.

        Returns:
            The rendered image, its structured data, layout, and seed used.
        """
        if seed is None:
            seed = self._base_seed + self._counter
            self._counter += 1

        rng = random.Random(seed)
        layout = layout or self.config.sample_layout(rng)
        produce = layout.preset is LayoutPreset.PRODUCE
        if produce != (self.config.layout.preset is LayoutPreset.PRODUCE):
            raise ValueError(
                "a produce layout and produce generator configuration are required together"
            )
        retail = layout.preset is LayoutPreset.RETAIL
        if retail != (self.config.layout.preset is LayoutPreset.RETAIL):
            raise ValueError(
                "a retail layout and retail generator configuration are required together"
            )
        fast_food = layout.preset in (LayoutPreset.FAST_FOOD, LayoutPreset.FAST_FOOD_HEBREW)
        hebrew_fast_food = layout.preset is LayoutPreset.FAST_FOOD_HEBREW
        restaurant = layout.preset is LayoutPreset.RESTAURANT
        style = self.config.fast_food
        if fast_food:
            font = style.font
            font_files = _HEBREW_FAST_FOOD_FONT_FILES if hebrew_fast_food else _FAST_FOOD_FONT_FILES
            candidates = (
                _HEBREW_FAST_FOOD_FONT_CANDIDATES
                if hebrew_fast_food
                else _FAST_FOOD_FONT_CANDIDATES
            )
            language = "hebrew" if hebrew_fast_food else "english"
            if hebrew_fast_food and font is None:
                font_path = language_dir(language) / _HEBREW_DEFAULT_FONT
            elif font is None or font == "auto":
                if self._custom_fonts:
                    font_path = random.Random(f"{seed}:font").choice(self._fonts.paths)
                else:
                    font = random.Random(f"{seed}:font").choice(candidates)
                    font_path = language_dir(language) / font_files[font]
            elif font in font_files:
                font_path = language_dir(language) / font_files[font]
            else:
                raise ValueError(
                    f"font {font!r} is not available for {layout.preset.value}; "
                    f"choose one of: {', '.join(candidates)}"
                )
        elif retail or produce:
            font_path = self._fonts.choose(random.Random(f"{seed}:{layout.preset.value}:font"))
        else:
            if self.config.language == "hebrew" and not self._custom_fonts:
                font_path = language_dir("hebrew") / _HEBREW_DEFAULT_FONT
            else:
                font_path = self._fonts.choose(rng)
        receipt = Receipt(
            self.config,
            self._catalog,
            rng,
            layout=layout,
            font_path=font_path,
            barcode_font_path=self._fonts.barcode_font,
            seed=seed,
            variation_seed=seed,
        )
        data = receipt.render()

        photo_config = self.config.photo
        if fast_food:
            overrides = photo_config.model_dump(exclude_unset=True) if photo_config else {}
            photo_config = _FAST_FOOD_PHOTO.model_copy(update=overrides)
            decorate = partial(
                decorate_fast_food,
                font_path=font_path,
                language="hebrew" if hebrew_fast_food else "english",
                header=Section.STORE in layout.sections,
                photographed=photo_config.enabled,
                seed=seed,
                stickers=_fast_food_toggle(style.stickers, seed, "stickers"),
                edge_print=_fast_food_toggle(style.edge_print, seed, "edge-print"),
                variations=style.variations,
            )
        elif restaurant:
            decorate = None
            overrides = photo_config.model_dump(exclude_unset=True) if photo_config else {}
            photo_config = _RESTAURANT_PHOTO.model_copy(update=overrides)
        elif retail:
            decorate = None
            overrides = photo_config.model_dump(exclude_unset=True) if photo_config else {}
            photo_config = _RETAIL_PHOTO.model_copy(update=overrides)
        elif produce and photo_config is not None:
            decorate = None
            photo_config = _PRODUCE_PHOTO.model_copy(
                update=photo_config.model_dump(exclude_unset=True)
            )
        else:
            decorate = None
            if photo_config is None:
                photo_config = PhotoConfig(enabled=layout.preset is LayoutPreset.THERMAL)
        photo = photo_config.enabled

        noise = self.config.noise
        noisy = noise.enabled and (fast_food or not photo or noise.scope == "image")
        noise_seed = noise.seed if noise.seed is not None else seed ^ _NOISE_SEED_MASK
        image = receipt.image
        if decorate is not None and not photo:
            image = decorate(image)
        if noisy and not photo:
            image = apply_noise(image, noise, seed=noise_seed)

        rotated = self.config.rotation.enabled and not photo
        if rotated:
            rotation_seed = (
                self.config.rotation.seed
                if self.config.rotation.seed is not None
                else seed ^ _ROTATION_SEED_MASK
            )
            image = apply_rotation(image, self.config.rotation, seed=rotation_seed)

        if photo:
            photo_seed = (
                photo_config.seed if photo_config.seed is not None else seed ^ _PHOTO_SEED_MASK
            )
            if decorate is not None:
                image = _apply_photo(
                    image,
                    photo_config,
                    seed=photo_seed,
                    decorate=decorate,
                    frame_aspect=0.75,
                    variations=style.variations,
                    paper_noise=partial(apply_noise, config=noise, seed=noise_seed)
                    if noisy and noise.scope == "receipt"
                    else None,
                )
            elif restaurant:
                image = _apply_photo(
                    image, photo_config, seed=photo_seed, frame_aspect=0.75, restaurant_frame=True
                )
            elif retail:
                image = _apply_photo(image, photo_config, seed=photo_seed, retail_paper=True)
            elif produce:
                image = _apply_photo(image, photo_config, seed=photo_seed, produce_frame=True)
            else:
                image = apply_photo(image, photo_config, seed=photo_seed)

        if photo and noisy and noise.scope == "image":
            image = apply_noise(image, noise, seed=noise_seed)

        return GeneratedReceipt(
            image=image,
            data=data,
            seed=seed,
            layout=layout,
            noisy=noisy,
            rotated=rotated,
            photo=photo,
        )


def generate_receipt(
    config: ReceiptConfig | None = None,
    *,
    seed: int | None = None,
    layout: Layout | None = None,
    catalog: Catalog | None = None,
    fonts: FontBook | None = None,
) -> GeneratedReceipt:
    """Generate one receipt without creating a long-lived generator."""
    return ReceiptGenerator(
        config,
        seed=seed,
        catalog=catalog,
        fonts=fonts,
    ).generate(layout=layout)
