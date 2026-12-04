"""Public generation API and receipt lifecycle."""

from __future__ import annotations

import random
import secrets
from functools import partial
from pathlib import Path

from .catalog import Catalog, FontBook
from .config import PhotoConfig, ReceiptConfig
from .fast_food_art import decorate_fast_food
from .fonts import select_font
from .infinite import render_infinite
from .layout import (
    BILINGUAL_RECEIPT_PRESETS,
    CAMERA_PRESETS,
    InfiniteLayout,
    Layout,
    LayoutPreset,
    Section,
)
from .models import GeneratedReceipt
from .noise import apply_noise
from .photo import _apply_photo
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
_SETTLED_TICKET_PHOTO = PhotoConfig(
    scale=1.42,
    margin=0.12,
    bend=0.26,
    shadow=0.48,
    lighting=0.20,
    fade=0.16,
    grain=1.2,
    blur=0.40,
    jpeg_quality=89,
)
_CLOSED_BILL_PHOTO = PhotoConfig(
    scale=1.5,
    margin=0.068,
    bend=0.15,
    shadow=0.30,
    lighting=0.07,
    fade=0.10,
    grain=0.7,
    blur=0.30,
    jpeg_quality=90,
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
_BILINGUAL_PHOTO_SETTINGS = {
    LayoutPreset.SETTLED_TICKET: _SETTLED_TICKET_PHOTO,
    LayoutPreset.CLOSED_BILL: _CLOSED_BILL_PHOTO,
}
_KIOSK_PHOTO = PhotoConfig(
    scale=1.50,
    margin=0.075,
    bend=0.26,
    shadow=0.40,
    lighting=0.09,
    fade=0.14,
    grain=1.1,
    blur=0.40,
    jpeg_quality=90,
)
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
_RESTAURANT_CHECK_FONT = "fast_food/fonts/Assistant[wght].ttf"
_KIOSK_FONT = "fast_food/fonts/TillMono-Regular.ttf"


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
        self._base_seed = secrets.randbelow(_MAX_SEED + 1) if seed is None else seed
        self._counter = 0
        if preset is LayoutPreset.INFINITE:
            if catalog is not None:
                raise ValueError(
                    "infinite layouts use the selected transaction's bundled catalogue"
                )
            self._catalog = None
            self._infinite_fonts = fonts
            return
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
        if preset in BILINGUAL_RECEIPT_PRESETS:
            if fonts is None:
                if catalog_language == "hebrew":
                    face = "fonts/Heebo-Medium.ttf"
                elif preset is LayoutPreset.GROCERY_VAT:
                    face = _FAST_FOOD_FONT_FILES["share-tech-mono"]
                else:
                    face = _TILL_CHECK_MONO
                fonts = FontBook(paths=(language_dir(catalog_language) / face,))
            if preset is LayoutPreset.SETTLED_TICKET:
                catalog_language = (
                    "english/restaurant" if catalog_language == "english" else "hebrew/fast_food"
                )
        if preset in (LayoutPreset.RESTAURANT_CHECK, LayoutPreset.RESTAURANT_CHECK_HEBREW):
            catalog_language = (
                "english/restaurant_check"
                if catalog_language == "english"
                else "hebrew/restaurant_check"
            )
            if fonts is None:
                fonts = FontBook(
                    paths=(language_dir("hebrew") / _RESTAURANT_CHECK_FONT,),
                )
        if preset is LayoutPreset.RESTAURANT and catalog_language == "english":
            catalog_language = "english/restaurant"
            if fonts is None:
                fonts = FontBook(paths=(language_dir("english") / _TILL_CHECK_MONO,))
        if preset is LayoutPreset.CAFE:
            catalog_language = f"{catalog_language}/cafe"
            if fonts is None:
                font_path = (
                    language_dir("english") / "fast_food/fonts/ShareTechMono-Regular.ttf"
                    if self.config.language == "english"
                    else language_dir("hebrew") / _HEBREW_DEFAULT_FONT
                )
                fonts = FontBook(paths=(font_path,))
        if preset is LayoutPreset.COMALITO and catalog_language == "english":
            catalog_language = "english/restaurant"
            if fonts is None:
                fonts = FontBook(paths=(language_dir("english") / _TILL_CHECK_MONO,))
        if preset is LayoutPreset.TEA_BAR:
            if catalog is not None:
                raise ValueError("tea-bar uses its own tea menu and merchant details")
            if fonts is None:
                face = (
                    _TILL_CHECK_MONO
                    if self.config.language == "english"
                    else "fonts/Heebo-Medium.ttf"
                )
                fonts = FontBook(paths=(language_dir(self.config.language) / face,))
        if preset is LayoutPreset.TABLE_SERVICE:
            catalog_language = (
                "english/restaurant"
                if self.config.language == "english"
                else "hebrew/table_service"
            )
            if fonts is None:
                font_path = self.config.table_service_font or str(
                    language_dir("hebrew") / "fonts/gishabd.ttf"
                )
                fonts = FontBook(paths=(Path(font_path),))
        if preset is LayoutPreset.RETAIL:
            catalog_language = f"{catalog_language}/retail"
            if fonts is None:
                face = (
                    _FAST_FOOD_FONT_FILES["share-tech-mono"]
                    if self.config.language == "english"
                    else _HEBREW_FAST_FOOD_FONT_FILES["heebo-medium"]
                )
                fonts = FontBook(paths=(language_dir(self.config.language) / face,))
        if preset is LayoutPreset.KIOSK and catalog_language == "english":
            catalog_language = "english/fast_food"
            if fonts is None:
                fonts = FontBook(paths=(language_dir("english") / _KIOSK_FONT,))
        if preset is LayoutPreset.KIOSK_HEBREW and catalog_language == "hebrew":
            catalog_language = "hebrew/fast_food"
            if fonts is None:
                fonts = FontBook(paths=(language_dir("hebrew") / _HEBREW_DEFAULT_FONT,))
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
        elif preset in BILINGUAL_RECEIPT_PRESETS and preset not in (
            LayoutPreset.SETTLED_TICKET,
            LayoutPreset.CAFE,
        ):
            if catalog is not None:
                raise ValueError(f"{preset.value} uses its own merchant and item profiles")
            self._catalog = None
        elif preset is LayoutPreset.CANTEEN_UK:
            if catalog is not None or (self.config.semantic and self.config.semantic.enabled):
                raise ValueError("canteen-uk uses its own fixed-price menus and transaction rules")
            self._catalog = None
            if fonts is None:
                font = (
                    "fonts/Heebo-Regular.ttf" if catalog_language == "hebrew" else _TILL_CHECK_MONO
                )
                fonts = FontBook(paths=(language_dir(catalog_language) / font,))
        elif preset is LayoutPreset.BIG_BOX:
            if catalog is not None:
                raise ValueError("big-box uses its own gift-card catalogue")
            self._catalog = None
            if fonts is None:
                font_file = (
                    "fonts/Heebo-Regular.ttf" if catalog_language == "hebrew" else _TILL_CHECK_MONO
                )
                fonts = FontBook(paths=(language_dir(catalog_language) / font_file,))
        elif preset is LayoutPreset.TEA_BAR:
            self._catalog = None
        else:
            self._catalog = catalog or Catalog.load(
                catalog_language,
                max_product_name_length=self.config.max_product_name_length,
            )
        self._fonts = fonts or FontBook.load(self.config.language)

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
        if (
            self.config.layout.preset is LayoutPreset.INFINITE
            or layout.preset is LayoutPreset.INFINITE
        ):
            if self.config.layout.preset is not LayoutPreset.INFINITE or not isinstance(
                layout, InfiniteLayout
            ):
                raise ValueError(
                    "an infinite layout and infinite configuration are required together"
                )
            return self._generate_infinite(layout, seed)
        canteen = layout.preset is LayoutPreset.CANTEEN_UK
        if canteen != (self.config.layout.preset is LayoutPreset.CANTEEN_UK):
            raise ValueError(
                "a canteen-uk layout and canteen-uk configuration are required together"
            )
        produce = layout.preset is LayoutPreset.PRODUCE
        cafe = layout.preset is LayoutPreset.CAFE
        if cafe != (self.config.layout.preset is LayoutPreset.CAFE):
            raise ValueError("a cafe layout and cafe generator configuration are required together")
        tea_bar = layout.preset is LayoutPreset.TEA_BAR
        if tea_bar != (self.config.layout.preset is LayoutPreset.TEA_BAR):
            raise ValueError(
                "a tea-bar layout and tea-bar generator configuration are required together"
            )
        if produce != (self.config.layout.preset is LayoutPreset.PRODUCE):
            raise ValueError(
                "a produce layout and produce generator configuration are required together"
            )
        if layout.preset != self.config.layout.preset and (
            layout.preset in BILINGUAL_RECEIPT_PRESETS
            or self.config.layout.preset in BILINGUAL_RECEIPT_PRESETS
        ):
            raise ValueError("the bilingual layout and generator configuration must match")
        table_service = layout.preset is LayoutPreset.TABLE_SERVICE
        if table_service != (self.config.layout.preset is LayoutPreset.TABLE_SERVICE):
            raise ValueError(
                "a table-service layout and table-service generator configuration are "
                "required together"
            )
        retail = layout.preset is LayoutPreset.RETAIL
        if retail != (self.config.layout.preset is LayoutPreset.RETAIL):
            raise ValueError(
                "a retail layout and retail generator configuration are required together"
            )
        big_box = layout.preset is LayoutPreset.BIG_BOX
        if big_box != (self.config.layout.preset is LayoutPreset.BIG_BOX):
            raise ValueError(
                "a big-box layout and big-box generator configuration are required together"
            )
        fast_food = layout.preset in (LayoutPreset.FAST_FOOD, LayoutPreset.FAST_FOOD_HEBREW)
        photo_config = self.config.photo
        if (
            layout.preset not in CAMERA_PRESETS
            and photo_config is not None
            and photo_config.enabled
        ):
            raise ValueError(
                "the camera pass is only available for the fast-food layouts "
                "and the settled-ticket and closed-bill layouts"
            )
        hebrew_fast_food = layout.preset is LayoutPreset.FAST_FOOD_HEBREW
        kiosk = layout.preset in (LayoutPreset.KIOSK, LayoutPreset.KIOSK_HEBREW)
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
            elif font == "diverse":
                font_path = select_font(layout.preset, language, "auto", seed)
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
        elif table_service:
            font_path = self._fonts.choose(random.Random(f"{seed}:table-service:font"))
        elif produce:
            selected = select_font(
                layout.preset, self.config.language, self.config.produce_font, seed
            )
            font_path = (
                selected
                if selected is not None
                else self._fonts.choose(random.Random(f"{seed}:produce:font"))
            )
        elif retail:
            font_path = self._fonts.choose(random.Random(f"{seed}:retail:font"))
        elif layout.preset in BILINGUAL_RECEIPT_PRESETS:
            font_path = self._fonts.choose(random.Random(f"{seed}:{layout.preset.value}:font"))
        elif canteen:
            font_path = self._fonts.choose(random.Random(f"{seed}:canteen:font"))
        elif big_box:
            font_path = self._fonts.choose(random.Random(f"{seed}:big-box:font"))
        elif layout.preset is LayoutPreset.TEA_BAR:
            font_path = self._fonts.paths[0]
        else:
            paid_check = layout.preset in (
                LayoutPreset.RESTAURANT_CHECK,
                LayoutPreset.RESTAURANT_CHECK_HEBREW,
            )
            if paid_check and self._custom_fonts:
                font_path = self._fonts.choose(random.Random(f"{seed}:restaurant-check:font"))
            elif paid_check:
                font_path = self._fonts.paths[0]
            else:
                selection_field = {
                    LayoutPreset.LEGACY: self.config.legacy_font,
                    LayoutPreset.CLASSIC: self.config.classic_font,
                    LayoutPreset.THERMAL: self.config.thermal_font,
                    LayoutPreset.RESTAURANT: self.config.restaurant_font,
                    LayoutPreset.PRODUCE: self.config.produce_font,
                }.get(layout.preset)
                selected = select_font(layout.preset, self.config.language, selection_field, seed)
                if selected is not None:
                    font_path = selected
                elif self.config.language == "hebrew" and not self._custom_fonts:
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
        elif photo_config is not None and layout.preset in _BILINGUAL_PHOTO_SETTINGS:
            overrides = photo_config.model_dump(exclude_unset=True)
            photo_config = _BILINGUAL_PHOTO_SETTINGS[layout.preset].model_copy(update=overrides)
            decorate = None
        elif retail:
            decorate = None
            overrides = photo_config.model_dump(exclude_unset=True) if photo_config else {}
            photo_config = _RETAIL_PHOTO.model_copy(update=overrides)
        elif produce and photo_config is not None:
            decorate = None
            photo_config = _PRODUCE_PHOTO.model_copy(
                update=photo_config.model_dump(exclude_unset=True)
            )
        elif kiosk and photo_config is not None:
            decorate = None
            photo_config = _KIOSK_PHOTO.model_copy(
                update=photo_config.model_dump(exclude_unset=True)
            )
        else:
            decorate = None
            if photo_config is None:
                photo_config = PhotoConfig(enabled=False)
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
            if retail or produce:
                frame_aspect = None
            elif layout.preset is LayoutPreset.CLOSED_BILL:
                frame_aspect = 0.61
            else:
                frame_aspect = 0.75
            image = _apply_photo(
                image,
                photo_config,
                seed=photo_seed,
                decorate=decorate,
                frame_aspect=frame_aspect,
                produce_frame=produce,
                retail_paper=retail,
                variations=style.variations if fast_food else (),
                paper_noise=partial(apply_noise, config=noise, seed=noise_seed)
                if noisy and noise.scope == "receipt"
                else None,
            )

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
            settings=(
                self.config
                if any(
                    (
                        self.config.legacy_font,
                        self.config.classic_font,
                        self.config.thermal_font,
                        self.config.restaurant_font,
                        self.config.produce_font,
                        self.config.infinite_font,
                        style.font,
                    )
                )
                else None
            ),
        )

    def _generate_infinite(self, layout: InfiniteLayout, seed: int) -> GeneratedReceipt:
        """Render an infinite layout and apply the standard flat capture effects."""
        if self.config.photo is not None and self.config.photo.enabled:
            raise ValueError("the camera pass is only available for the fast-food layouts")
        if self.config.layout.infinite_language not in (None, layout.language):
            raise ValueError("the sampled layout does not match the pinned language")
        # Copying a Pydantic model can bypass its validators.
        layout = InfiniteLayout.model_validate(layout.model_dump())
        selection = self.config.infinite_font
        if selection == "auto" and layout.language == "hebrew":
            selection = None
        selected = select_font(layout.preset, layout.language, selection, seed)
        data, image = render_infinite(
            self.config,
            layout,
            seed,
            fonts=self._infinite_fonts,
            font_path=selected,
        )
        noise = self.config.noise
        rotation = self.config.rotation
        if noise.enabled:
            noise_seed = noise.seed if noise.seed is not None else seed ^ _NOISE_SEED_MASK
            image = apply_noise(image, noise, seed=noise_seed)
        if rotation.enabled:
            rotation_seed = (
                rotation.seed if rotation.seed is not None else seed ^ _ROTATION_SEED_MASK
            )
            image = apply_rotation(image, rotation, seed=rotation_seed)
        return GeneratedReceipt(
            image=image,
            data=data,
            seed=seed,
            layout=layout,
            noisy=noise.enabled,
            rotated=rotation.enabled,
            settings=self.config,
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
