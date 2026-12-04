"""Validated settings for receipt generation and scanner noise."""

from __future__ import annotations

import random
from typing import Literal, Self, get_args

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .fonts import font_choices
from .layout import (
    BILINGUAL_RECEIPT_PRESETS,
    CAMERA_PRESETS,
    INFINITE_MIN_WIDTH,
    INFINITE_WIDTH_RANGE,
    RESTAURANT_CHECK_SECTIONS,
    Layout,
    LayoutConfig,
    LayoutPreset,
)

_BILINGUAL_CONTENT_DEFAULTS = {
    LayoutPreset.SETTLED_TICKET: ("en_US", 2, 2, 0.095),
    LayoutPreset.SPLIT_SEAT: ("en_US", 5, 8, 0.07),
    LayoutPreset.GROCERY_VAT: ("en_ZA", 10, 14, 0.15),
    LayoutPreset.CAFE_NOTE: ("fr_FR", 3, 3, 0.10),
    LayoutPreset.CLOSED_BILL: ("id_ID", 5, 5, 0.0),
    LayoutPreset.CAFE: ("en_SG", 10, 14, 0.09),
}


class NoiseConfig(BaseModel):
    """Settings for the Augraphy scanner-noise pass.

    Attributes:
        enabled: Apply noise after rendering. Enabled by default.
        probability: Probability for the four ink effects (texture, scribbles,
            noisy lines, dirty drum).
        letterpress_probability: Probability for the letterpress effect.
        seed: Optional seed used only for noise. When omitted, the receipt seed
            is mixed into a separate noise seed, so the same receipt is stable.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    enabled: bool = True
    scope: Literal["receipt", "image"] = "receipt"
    probability: float = Field(default=0.4, ge=0.0, le=1.0)
    letterpress_probability: float = Field(default=0.9, ge=0.0, le=1.0)
    seed: int | None = None


class RotationConfig(BaseModel):
    """Settings for 2D and perspective (3D-style) page rotation.

    Attributes:
        enabled: Apply rotation after rendering and noise. Enabled by default.
        max_angle: Maximum absolute in-plane angle in degrees.
        perspective_probability: Chance of applying a perspective tilt.
        max_perspective: Maximum corner displacement as a fraction of the
            shorter page dimension.
        seed: Optional seed used only for rotation.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    enabled: bool = True
    max_angle: float = Field(default=1.5, ge=0.0, le=15.0)
    perspective_probability: float = Field(default=0.35, ge=0.0, le=1.0)
    max_perspective: float = Field(default=0.03, ge=0.0, le=0.15)
    seed: int | None = None


class PhotoConfig(BaseModel):
    """Settings for the photo-realistic camera pass.

    The pass turns a flat rendered receipt into a phone-photo scene: colored
    thermal paper, a bent page, the bundled light-wood tabletop, a contact
    shadow, uneven lighting, and JPEG grain. It is available for both fast-food
    layouts, the settled ticket, and the closed bill.

    Attributes:
        enabled: Apply the photo pass. Disabled leaves a flat rendered image.
        background: The bundled light-wood tabletop, the only supported surface.
        scale: Upscale factor applied before bending; larger values look more
            like a high-resolution phone photo but cost more time.
        margin: Background margin around the receipt as a fraction of its size.
        bend: Strength of the legacy cylindrical bend and the camera
            keystone, from 0 to 1. The fast-food ``bend`` variation samples its
            paper surface separately.
        shadow: Strength of the contact and ambient shadows.
        lighting: Strength of the directional light and vignette.
        fade: Strength of thermal-print fading and banding.
        grain: Standard deviation of the final sensor grain.
        blur: Radius of the final camera blur.
        jpeg_quality: JPEG quality used for the final compression pass.
        seed: Optional seed used only for the photo pass.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    enabled: bool = True
    background: Literal["light-wood"] = "light-wood"
    scale: float = Field(default=1.45, ge=1.0, le=3.0)
    margin: float = Field(default=0.15, ge=0.05, le=0.6)
    bend: float = Field(default=0.65, ge=0.0, le=1.0)
    shadow: float = Field(default=0.62, ge=0.0, le=1.0)
    lighting: float = Field(default=0.26, ge=0.0, le=0.8)
    fade: float = Field(default=0.24, ge=0.0, le=0.8)
    grain: float = Field(default=1.8, ge=0.0, le=12.0)
    blur: float = Field(default=0.55, ge=0.0, le=3.0)
    jpeg_quality: int = Field(default=86, ge=30, le=100)
    seed: int | None = None


FastFoodVariation = Literal[
    "background",
    "angle",
    "shadow",
    "bend",
    "length",
    "edge",
    "reverse",
    "columns",
    "pickup-spacing",
    "stamps",
]
FAST_FOOD_VARIATIONS = get_args(FastFoodVariation)
# ``stamps`` stays opt-in until the look is approved, so existing seeds keep
# their exact two fixed seals.
DEFAULT_FAST_FOOD_VARIATIONS = tuple(
    variation for variation in FAST_FOOD_VARIATIONS if variation != "stamps"
)

FastFoodFont = Literal[
    "share-tech-mono",
    "till-check-mono",
    "till-mono",
    "ibm-plex-mono",
    "courier",
    "heebo",
    "heebo-medium",
    "heebo-bold",
    "david",
    "arial",
    "gisha",
    "calibri",
    "alef",
    "assistant",
    "rubik",
    "noto-sans-hebrew",
    "noto-sans-mono",
    "auto",
    "diverse",
]
FAST_FOOD_FONTS = get_args(FastFoodFont)
LayoutFont = str | None


class FastFoodConfig(BaseModel):
    """Independent fast-food appearance controls. Auto choices use the receipt seed.

    Font names are language-specific: the English pool uses the monospaced faces
    and the Hebrew pool uses Hebrew faces. A mismatched explicit font is rejected
    when the receipt is generated.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    font: FastFoodFont | None = None
    stickers: bool | Literal["auto"] = True
    edge_print: bool | Literal["auto"] = True
    variations: tuple[FastFoodVariation, ...] = DEFAULT_FAST_FOOD_VARIATIONS


class SemanticConfig(BaseModel):
    """Opt-in coherent merchant, menu, and transaction generation.

    Attributes:
        enabled: Use a merchant profile and validated integer-cent arithmetic
            instead of the legacy independent random choices. Off by default so
            existing seeds render byte-identical output.
        profile_id: Force one bundled merchant profile. When omitted, the seed
            chooses among the profiles bundled for the layout's family.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    enabled: bool = False
    profile_id: str | None = None


class ReceiptConfig(BaseModel):
    """Everything that controls the look and contents of one receipt.

    Layout geometry is normally sampled from :attr:`layout`. The ``width``,
    ``height``, and ``text_size`` fields are optional exact overrides for
    callers that need one fixed value.

    Attributes:
        layout: Randomization rules and rendering template.
        width: Exact canvas width override, if any.
        height: Exact initial canvas height override, if any.
        text_size: Exact body text size override, if any.
        language: Resource folder containing fonts, products, and stores.
        faker_locale: Locale used for addresses, domains, and email addresses.
        direction: Text direction passed to Pillow. Hebrew uses ``rtl``.
        max_product_name_length: Product names at or above this length are
            excluded when loading a name catalogue. The produce renderer fits
            names from its merchant profiles to the available width.
        min_items: Fewest line items on a receipt.
        max_items: Most line items on a receipt.
        vat_rate: Tax rate. Grocery VAT and café prices already include tax.
        barcode_width: Rendered barcode width, clamped to the canvas width.
        noise: Scanner-noise settings.
        rotation: 2D and perspective rotation settings.
        photo: Camera-pass settings. ``None`` enables it for both fast-food
            layouts. The settled ticket and closed bill support explicit
            enablement. The pass always uses the bundled light-wood tabletop.
        photo: Camera-pass settings. ``None`` enables it for thermal, restaurant,
            retail, and both fast-food layouts.
        fast_food: Appearance overrides for both fast-food layouts.
        table_service_font: Explicit typeface for the table-service layout.
        legacy_font: Optional legacy typeface name or ``auto``.
        classic_font: Optional classic typeface name or ``auto``.
        thermal_font: Optional thermal typeface name or ``auto``.
        restaurant_font: Optional restaurant typeface name or ``auto``.
        produce_font: Optional produce typeface name or ``auto``.
        infinite_font: Optional infinite typeface name or ``auto``.
        semantic: Opt-in coherent merchant and transaction generation.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    layout: LayoutConfig = Field(default_factory=LayoutConfig)
    width: int | None = Field(default=None, ge=200)
    height: int | None = Field(default=None, ge=200)
    text_size: int | None = Field(default=None, ge=6)
    language: str = Field(default="hebrew", min_length=1)
    faker_locale: str = Field(default="he_IL", min_length=1)
    direction: Literal["rtl", "ltr"] = "rtl"
    max_product_name_length: int = Field(default=20, ge=2)
    min_items: int = Field(default=1, ge=1)
    max_items: int = Field(default=8, ge=1)
    vat_rate: float = Field(default=0.18, ge=0.0, lt=1.0)
    barcode_width: int = Field(default=300, ge=1)
    noise: NoiseConfig = Field(default_factory=NoiseConfig)
    rotation: RotationConfig = Field(default_factory=RotationConfig)
    photo: PhotoConfig | None = None
    table_service_font: str | None = None
    fast_food: FastFoodConfig = Field(default_factory=FastFoodConfig)
    legacy_font: LayoutFont = None
    classic_font: LayoutFont = None
    thermal_font: LayoutFont = None
    restaurant_font: LayoutFont = None
    produce_font: LayoutFont = None
    infinite_font: LayoutFont = None
    semantic: SemanticConfig | None = None

    @model_validator(mode="before")
    @classmethod
    def _default_preset_content(cls, values: object) -> object:
        """Set family-specific content defaults while honoring overrides."""
        if not isinstance(values, dict):
            return values
        layout = values.get("layout")
        preset = (
            layout.get("preset") if isinstance(layout, dict) else getattr(layout, "preset", None)
        )
        if preset == LayoutPreset.FAST_FOOD:
            style = values.get("fast_food")
            variations = (
                style.get("variations", DEFAULT_FAST_FOOD_VARIATIONS)
                if isinstance(style, dict)
                else getattr(style, "variations", DEFAULT_FAST_FOOD_VARIATIONS)
            )
            varied_length = (
                isinstance(variations, (tuple, list, set, frozenset)) and "length" in variations
            )
            return {
                "language": "english",
                "faker_locale": "en_US",
                "direction": "ltr",
                "max_product_name_length": 26,
                "min_items": 2 if varied_length else 7,
                "max_items": 14 if varied_length else 10,
                "vat_rate": 0.0825,
                **values,
            }

        if preset == LayoutPreset.FAST_FOOD_HEBREW:
            style = values.get("fast_food")
            variations = (
                style.get("variations", DEFAULT_FAST_FOOD_VARIATIONS)
                if isinstance(style, dict)
                else getattr(style, "variations", DEFAULT_FAST_FOOD_VARIATIONS)
            )
            varied_length = (
                isinstance(variations, (tuple, list, set, frozenset)) and "length" in variations
            )
            return {
                "language": "hebrew",
                "faker_locale": "he_IL",
                "direction": "rtl",
                "max_product_name_length": 26,
                "min_items": 2 if varied_length else 7,
                "max_items": 14 if varied_length else 10,
                "vat_rate": 0.18,
                **values,
            }

        if preset in BILINGUAL_RECEIPT_PRESETS:
            market, minimum, maximum, rate = _BILINGUAL_CONTENT_DEFAULTS[preset]
            language = values.get("language", "english")
            hebrew = language == "hebrew"
            defaults: dict[str, object] = {
                "language": language,
                "faker_locale": "he_IL" if hebrew else market,
                "direction": "rtl" if hebrew else "ltr",
                "max_product_name_length": 30,
                "min_items": minimum,
                "max_items": maximum,
                "vat_rate": rate,
            }
            if preset == LayoutPreset.SETTLED_TICKET:
                defaults["noise"] = {"enabled": False}
                defaults["rotation"] = {"enabled": False}
            if preset == LayoutPreset.CAFE:
                defaults["max_product_name_length"] = 24
            return {**defaults, **values}
        if preset in (LayoutPreset.KIOSK, LayoutPreset.KIOSK_HEBREW):
            hebrew = preset is LayoutPreset.KIOSK_HEBREW
            return {
                "language": "hebrew" if hebrew else "english",
                "faker_locale": "he_IL" if hebrew else "en_US",
                "direction": "rtl" if hebrew else "ltr",
                "max_product_name_length": 26,
                "min_items": 3,
                "max_items": 8,
                "vat_rate": 0.18 if hebrew else 0.09,
                **values,
            }

        if preset == LayoutPreset.RESTAURANT:
            return {
                "language": "english",
                "faker_locale": "en_US",
                "direction": "ltr",
                "max_product_name_length": 28,
                "min_items": 2,
                "max_items": 6,
                "vat_rate": 0.0775,
                **values,
            }

        if preset == LayoutPreset.COMALITO:
            return {
                "language": "english",
                "faker_locale": "en_US",
                "direction": "ltr",
                "min_items": 2,
                "max_items": 2,
                "vat_rate": 0.09,
                **values,
            }
        if preset == LayoutPreset.TEA_BAR:
            hebrew = values.get("language") == "hebrew"
            return {
                "language": "hebrew" if hebrew else "english",
                "faker_locale": "he_IL" if hebrew else "en_SG",
                "direction": "rtl" if hebrew else "ltr",
                "max_product_name_length": 30,
                "min_items": 1,
                "max_items": 5,
                "vat_rate": 0.18 if hebrew else 0.09,
                **values,
            }
        if preset == LayoutPreset.TABLE_SERVICE:
            language = values.get("language", "english")
            hebrew = language == "hebrew"
            defaults: dict[str, object] = {
                "language": language,
                "faker_locale": "he_IL" if hebrew else "en_US",
                "direction": "rtl" if hebrew else "ltr",
                "max_product_name_length": 30,
                "min_items": 3,
                "max_items": 3,
                "vat_rate": 0.18 if hebrew else 0.0885,
            }
            if values.get("noise") is None:
                defaults["noise"] = {"enabled": False}
            if values.get("rotation") is None:
                defaults["rotation"] = {"enabled": False}
            if values.get("photo") is None:
                defaults["photo"] = {"enabled": False}
            return {**defaults, **values}
        if preset == LayoutPreset.RESTAURANT_CHECK:
            return {
                "language": "english",
                "faker_locale": "en_US",
                "direction": "ltr",
                "max_product_name_length": 34,
                "min_items": 2,
                "max_items": 7,
                "vat_rate": 0.08875,
                "noise": NoiseConfig(enabled=False),
                **values,
            }
        if preset == LayoutPreset.RESTAURANT_CHECK_HEBREW:
            return {
                "language": "hebrew",
                "faker_locale": "he_IL",
                "direction": "rtl",
                "max_product_name_length": 34,
                "min_items": 2,
                "max_items": 7,
                "vat_rate": 0.08875,
                "noise": NoiseConfig(enabled=False),
                **values,
            }
        if preset == LayoutPreset.PRODUCE:
            return {
                "language": "english",
                "faker_locale": "en_US",
                "direction": "ltr",
                "min_items": 12,
                "max_items": 18,
                "vat_rate": 0.0,
                **values,
            }
        if preset == LayoutPreset.RETAIL:
            hebrew = values.get("language") == "hebrew"
            return {
                "language": "hebrew" if hebrew else "english",
                "faker_locale": "he_IL" if hebrew else "en_US",
                "direction": "rtl" if hebrew else "ltr",
                "max_product_name_length": 24,
                "min_items": 2,
                "max_items": 8,
                "vat_rate": 0.18 if hebrew else 0.075,
                "barcode_width": 344,
                **values,
            }
        if preset == LayoutPreset.BIG_BOX:
            hebrew = values.get("language") == "hebrew"
            return {
                "language": "hebrew" if hebrew else "english",
                "faker_locale": "he_IL" if hebrew else "en_US",
                "direction": "rtl" if hebrew else "ltr",
                "min_items": 1,
                "max_items": 1,
                "vat_rate": 0.075,
                **values,
            }
        if preset == LayoutPreset.CANTEEN_UK:
            return {
                "language": "english",
                "faker_locale": "en_GB",
                "direction": "rtl" if values.get("language") == "hebrew" else "ltr",
                "min_items": 3,
                "max_items": 8,
                "vat_rate": 0.20,
                **values,
            }
        return values

    @model_validator(mode="after")
    def _validate_content(self) -> Self:
        """Reject an inverted item range or a locale incompatible with the preset."""
        if self.max_items < self.min_items:
            raise ValueError("max_items cannot be smaller than min_items")
        font_fields = {
            "legacy_font": self.legacy_font,
            "classic_font": self.classic_font,
            "thermal_font": self.thermal_font,
            "restaurant_font": self.restaurant_font,
            "produce_font": self.produce_font,
            "infinite_font": self.infinite_font,
        }
        allowed_fonts = {
            None: {"legacy_font", "classic_font"},
            LayoutPreset.LEGACY: {"legacy_font"},
            LayoutPreset.CLASSIC: {"classic_font"},
            LayoutPreset.THERMAL: {"thermal_font"},
            LayoutPreset.RESTAURANT: {"restaurant_font"},
            LayoutPreset.PRODUCE: {"produce_font"},
            LayoutPreset.INFINITE: {"infinite_font"},
        }.get(self.layout.preset, set())
        selector_presets = {
            "legacy_font": LayoutPreset.LEGACY,
            "classic_font": LayoutPreset.CLASSIC,
            "thermal_font": LayoutPreset.THERMAL,
            "restaurant_font": LayoutPreset.RESTAURANT,
            "produce_font": LayoutPreset.PRODUCE,
            "infinite_font": LayoutPreset.INFINITE,
        }
        for field, value in font_fields.items():
            if value is not None and field not in allowed_fonts:
                raise ValueError(f"{field} is only valid for its matching layout")
            if value is not None and not (field == "infinite_font" and value == "auto"):
                language = (
                    self.layout.infinite_language if field == "infinite_font" else self.language
                )
                if language == "english" or field != "infinite_font":
                    choices = font_choices(selector_presets[field], language or self.language)
                    if value not in (*choices, "auto"):
                        raise ValueError(f"{field} must be one of: {', '.join((*choices, 'auto'))}")
                elif value != "auto":
                    raise ValueError(
                        "an explicit infinite_font requires infinite_language='english'"
                    )
        if self.layout.preset is LayoutPreset.PRODUCE and (
            self.language != "english" or self.direction != "ltr"
        ):
            raise ValueError("produce requires English left-to-right content")
        if self.layout.preset is LayoutPreset.RESTAURANT_CHECK and (
            self.language != "english" or self.direction != "ltr"
        ):
            raise ValueError("restaurant-check requires English left-to-right content")
        if self.layout.preset is LayoutPreset.RESTAURANT_CHECK_HEBREW and (
            self.language != "hebrew" or self.direction != "rtl"
        ):
            raise ValueError("restaurant-check-hebrew requires Hebrew right-to-left content")
        if self.layout.preset in (
            LayoutPreset.RESTAURANT_CHECK,
            LayoutPreset.RESTAURANT_CHECK_HEBREW,
        ) and (
            self.layout.shuffle_probability > 0
            or self.layout.include_probability < 1
            or (
                self.layout.sections is not None
                and self.layout.sections != RESTAURANT_CHECK_SECTIONS
            )
        ):
            raise ValueError("restaurant-check section order is fixed")
        if (
            self.layout.preset
            in (LayoutPreset.RESTAURANT_CHECK, LayoutPreset.RESTAURANT_CHECK_HEBREW)
            and self.semantic is not None
            and self.semantic.enabled
        ):
            raise ValueError("semantic mode is not supported for restaurant-check layouts")
        if self.layout.preset is LayoutPreset.INFINITE:
            if (
                self.infinite_font not in (None, "auto")
                and self.layout.infinite_language != "english"
            ):
                raise ValueError("an explicit infinite_font requires infinite_language='english'")
            width_range = self.layout.width or INFINITE_WIDTH_RANGE
            maximum_width = self.width if self.width is not None else width_range.maximum
            if maximum_width < INFINITE_MIN_WIDTH:
                raise ValueError(f"infinite layout width must be at least {INFINITE_MIN_WIDTH} px")
            if self.text_size is not None and 10 * self.text_size > maximum_width:
                raise ValueError("infinite layout text size is too large for the allowed width")
            if self.semantic is not None and self.semantic.profile_id is not None:
                raise ValueError("infinite layouts select a merchant profile for each transaction")
        preset = self.layout.preset
        if preset in BILINGUAL_RECEIPT_PRESETS and (
            (self.language, self.direction) not in (("english", "ltr"), ("hebrew", "rtl"))
        ):
            raise ValueError(f"{preset.value} requires English LTR or Hebrew RTL content")
        if preset is LayoutPreset.CLOSED_BILL and self.vat_rate != 0.0:
            raise ValueError("the closed-bill layout uses a zero tax rate")
        if (
            preset in BILINGUAL_RECEIPT_PRESETS
            and self.semantic is not None
            and self.semantic.enabled
        ):
            raise ValueError(f"{preset.value} does not use semantic merchant profiles")
        if self.photo is not None and self.photo.enabled and preset not in CAMERA_PRESETS:
            raise ValueError(
                "the camera pass is only available for the fast-food layouts "
                "and the settled-ticket and closed-bill layouts"
            )
            raise ValueError("the camera pass is only available for the fast-food layouts")
        if self.layout.preset is LayoutPreset.TABLE_SERVICE and (
            (self.language, self.direction) not in (("english", "ltr"), ("hebrew", "rtl"))
        ):
            raise ValueError("table-service requires English LTR or Hebrew RTL content")
        if self.layout.preset is LayoutPreset.TEA_BAR:
            if (self.language, self.direction) not in (("english", "ltr"), ("hebrew", "rtl")):
                raise ValueError("tea-bar requires English LTR or Hebrew RTL content")
            if self.semantic is not None and self.semantic.enabled:
                raise ValueError("tea-bar does not use semantic merchant profiles")
        if (
            self.layout.preset is LayoutPreset.TABLE_SERVICE
            and self.semantic is not None
            and self.semantic.enabled
        ):
            raise ValueError("table-service does not use semantic merchant profiles")
        if self.layout.preset is LayoutPreset.RETAIL:
            if (self.language, self.direction) not in (("english", "ltr"), ("hebrew", "rtl")):
                raise ValueError("retail requires English LTR or Hebrew RTL content")
            if self.semantic is not None and self.semantic.enabled:
                raise ValueError("retail does not use semantic merchant profiles")
        if self.layout.preset is LayoutPreset.CANTEEN_UK and (
            (self.language, self.direction) not in (("english", "ltr"), ("hebrew", "rtl"))
        ):
            raise ValueError("canteen-uk requires English LTR or Hebrew RTL content")
        if self.layout.preset is LayoutPreset.BIG_BOX:
            if (self.language, self.direction) not in (("english", "ltr"), ("hebrew", "rtl")):
                raise ValueError("big-box requires English LTR or Hebrew RTL content")
            if self.semantic is not None and (
                self.semantic.enabled or self.semantic.profile_id is not None
            ):
                raise ValueError("big-box uses its own gift-card transaction model")
        if self.layout.preset is LayoutPreset.KIOSK and (
            self.language != "english" or self.direction != "ltr"
        ):
            raise ValueError("kiosk requires English left-to-right content")
        if self.layout.preset is LayoutPreset.KIOSK_HEBREW and (
            self.language != "hebrew" or self.direction != "rtl"
        ):
            raise ValueError("kiosk-hebrew requires Hebrew right-to-left content")
        return self

    def sample_layout(self, rng: random.Random) -> Layout:
        """Sample a concrete layout using this configuration's overrides."""
        return self.layout.sample(
            rng,
            width=self.width,
            height=self.height,
            text_size=self.text_size,
        )
