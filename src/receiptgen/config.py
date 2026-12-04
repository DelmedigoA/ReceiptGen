"""Validated settings for English receipt generation and print effects."""

from __future__ import annotations

import random
from pathlib import Path
from typing import Literal, Self, get_args

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .data.fonts import font_choices
from .layout import (
    INFINITE_MIN_WIDTH,
    INFINITE_WIDTH_RANGE,
    RESTAURANT_CHECK_SECTIONS,
    Layout,
    LayoutConfig,
    LayoutPreset,
)


class RotationConfig(BaseModel):
    """Settings for document rotation and perspective transforms."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    enabled: bool = False
    max_angle: float = Field(default=1.5, ge=0.0, le=15.0)
    perspective_probability: float = Field(default=0.35, ge=0.0, le=1.0)
    max_perspective: float = Field(default=0.03, ge=0.0, le=0.15)
    seed: int | None = None


class WrinkleConfig(BaseModel):
    """Settings for paper wrinkle shading."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    enabled: bool = True


class NoiseConfig(BaseModel):
    """Settings for document scanner texture, wrinkles, and geometry."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    enabled: bool = False
    scope: Literal["receipt", "image"] = "receipt"
    probability: float = Field(default=0.4, ge=0.0, le=1.0)
    letterpress_probability: float = Field(default=0.9, ge=0.0, le=1.0)
    seed: int | None = None
    rotation: RotationConfig = Field(default_factory=lambda: RotationConfig(enabled=True))
    wrinkles: WrinkleConfig = Field(default_factory=WrinkleConfig)


class CameraNoiseConfig(BaseModel):
    """Settings for noise added to the complete camera image."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    enabled: bool = False
    strength: float = Field(default=0.02, ge=0.0, le=0.2)
    seed: int | None = None


class CameraConfig(BaseModel):
    """Settings for optional camera framing and camera-level noise."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    enabled: bool = False
    noise: CameraNoiseConfig = Field(default_factory=CameraNoiseConfig)


FastFoodVariation = Literal["length", "columns", "pickup-spacing"]
FAST_FOOD_VARIATIONS = get_args(FastFoodVariation)
DEFAULT_FAST_FOOD_VARIATIONS = tuple(
    variation for variation in FAST_FOOD_VARIATIONS if variation != "stamps"
)
FastFoodFont = Literal[
    "share-tech-mono",
    "till-check-mono",
    "till-mono",
    "ibm-plex-mono",
    "courier",
    "noto-sans-mono",
    "auto",
]
FAST_FOOD_FONTS = get_args(FastFoodFont)
LayoutFont = str | None


class FastFoodConfig(BaseModel):
    """Print-level variation controls for fast-food receipts."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    font: FastFoodFont | None = None
    back_print: bool = True
    edge_print: bool = True
    variations: tuple[FastFoodVariation, ...] = DEFAULT_FAST_FOOD_VARIATIONS


class SemanticConfig(BaseModel):
    """Opt-in coherent merchant and transaction generation."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    enabled: bool = False
    profile_id: str | None = None


_CONTENT_DEFAULTS: dict[LayoutPreset, dict[str, object]] = {
    LayoutPreset.FAST_FOOD: {
        "faker_locale": "en_US",
        "max_product_name_length": 26,
        "min_items": 7,
        "max_items": 10,
        "vat_rate": 0.0825,
    },
    LayoutPreset.RESTAURANT: {
        "faker_locale": "en_US",
        "max_product_name_length": 28,
        "min_items": 2,
        "max_items": 6,
        "vat_rate": 0.0775,
    },
    LayoutPreset.SETTLED_TICKET: {
        "faker_locale": "en_US",
        "min_items": 2,
        "max_items": 2,
        "vat_rate": 0.095,
    },
    LayoutPreset.SPLIT_SEAT: {
        "faker_locale": "en_US",
        "min_items": 5,
        "max_items": 8,
        "vat_rate": 0.07,
    },
    LayoutPreset.GROCERY_VAT: {
        "faker_locale": "en_ZA",
        "min_items": 10,
        "max_items": 14,
        "vat_rate": 0.15,
    },
    LayoutPreset.CAFE_NOTE: {
        "faker_locale": "en_US",
        "min_items": 3,
        "max_items": 3,
        "vat_rate": 0.10,
    },
    LayoutPreset.CLOSED_BILL: {
        "faker_locale": "en_US",
        "min_items": 5,
        "max_items": 5,
        "vat_rate": 0.0,
    },
    LayoutPreset.CAFE: {
        "faker_locale": "en_SG",
        "max_product_name_length": 24,
        "min_items": 10,
        "max_items": 14,
        "vat_rate": 0.09,
    },
    LayoutPreset.TEA_BAR: {
        "faker_locale": "en_SG",
        "max_product_name_length": 30,
        "min_items": 1,
        "max_items": 5,
        "vat_rate": 0.09,
    },
    LayoutPreset.COMALITO: {
        "faker_locale": "en_SG",
        "min_items": 2,
        "max_items": 2,
        "vat_rate": 0.09,
    },
    LayoutPreset.TABLE_SERVICE: {
        "faker_locale": "en_US",
        "max_product_name_length": 30,
        "min_items": 3,
        "max_items": 3,
        "vat_rate": 0.0885,
    },
    LayoutPreset.RESTAURANT_CHECK: {
        "faker_locale": "en_US",
        "max_product_name_length": 34,
        "min_items": 2,
        "max_items": 7,
        "vat_rate": 0.08875,
    },
    LayoutPreset.RETAIL: {
        "faker_locale": "en_US",
        "max_product_name_length": 24,
        "min_items": 2,
        "max_items": 8,
        "vat_rate": 0.075,
        "barcode_width": 344,
    },
    LayoutPreset.CANTEEN_UK: {
        "faker_locale": "en_GB",
        "min_items": 3,
        "max_items": 8,
        "vat_rate": 0.20,
    },
    LayoutPreset.BIG_BOX: {
        "faker_locale": "en_US",
        "min_items": 1,
        "max_items": 1,
        "vat_rate": 0.075,
    },
    LayoutPreset.KIOSK: {
        "faker_locale": "en_SG",
        "max_product_name_length": 26,
        "min_items": 3,
        "max_items": 8,
        "vat_rate": 0.09,
    },
    LayoutPreset.PRODUCE: {
        "faker_locale": "en_US",
        "min_items": 12,
        "max_items": 18,
        "vat_rate": 0.0,
    },
    LayoutPreset.BBQ: {
        "faker_locale": "en_US",
        "max_product_name_length": 24,
        "min_items": 2,
        "max_items": 8,
        "vat_rate": 0.0725,
        "barcode_width": 344,
    },
    LayoutPreset.FUEL: {
        "faker_locale": "en_US",
        "max_product_name_length": 26,
        "min_items": 1,
        "max_items": 1,
        "vat_rate": 0.0,
    },
    LayoutPreset.PHARMACY: {
        "faker_locale": "en_US",
        "max_product_name_length": 32,
        "min_items": 1,
        "max_items": 4,
        "vat_rate": 0.0,
        "barcode_width": 320,
    },
    LayoutPreset.WAREHOUSE: {
        "faker_locale": "en_US",
        "max_product_name_length": 24,
        "min_items": 10,
        "max_items": 16,
        "vat_rate": 0.0375,
    },
}


class ReceiptConfig(BaseModel):
    """Settings for layout, content, paper finish, and font selection."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    layout: LayoutConfig = Field(default_factory=LayoutConfig)
    width: int | None = Field(default=None, ge=200)
    height: int | None = Field(default=None, ge=200)
    text_size: int | None = Field(default=None, ge=6)
    faker_locale: str = Field(default="en_US", min_length=1)
    max_product_name_length: int = Field(default=20, ge=2)
    min_items: int = Field(default=1, ge=1)
    max_items: int = Field(default=8, ge=1)
    vat_rate: float = Field(default=0.0825, ge=0.0, lt=1.0)
    barcode_width: int = Field(default=300, ge=1)
    noise: NoiseConfig = Field(default_factory=NoiseConfig)
    camera: CameraConfig = Field(default_factory=CameraConfig)
    # Compatibility settings retained for existing callers during this refactor.
    rotation: RotationConfig = Field(default_factory=RotationConfig)
    background: bool = False
    table_service_font: Path | None = None
    fast_food: FastFoodConfig = Field(default_factory=FastFoodConfig)
    restaurant_font: LayoutFont = None
    produce_font: LayoutFont = None
    infinite_font: LayoutFont = None
    semantic: SemanticConfig | None = None

    @model_validator(mode="before")
    @classmethod
    def _default_preset_content(cls, values: object) -> object:
        """Apply family settings while allowing callers to override each value."""
        if not isinstance(values, dict):
            return values
        legacy_rotation = values.get("rotation")
        if legacy_rotation is not None:
            noise = values.get("noise")
            if isinstance(noise, NoiseConfig):
                values["noise"] = noise.model_copy(update={"rotation": legacy_rotation})
            elif isinstance(noise, dict):
                noise = dict(noise)
                noise.setdefault("rotation", legacy_rotation)
                values["noise"] = noise
            else:
                values["noise"] = {"rotation": legacy_rotation}
        layout = values.get("layout")
        preset = (
            layout.get("preset") if isinstance(layout, dict) else getattr(layout, "preset", None)
        )
        if preset is None:
            return values
        defaults = _CONTENT_DEFAULTS.get(preset)
        if defaults is None:
            return values
        if preset is LayoutPreset.FAST_FOOD:
            fast_food = values.get("fast_food")
            variations = (
                fast_food.get("variations", DEFAULT_FAST_FOOD_VARIATIONS)
                if isinstance(fast_food, dict)
                else getattr(fast_food, "variations", DEFAULT_FAST_FOOD_VARIATIONS)
            )
            if "length" in variations:
                defaults = {**defaults, "min_items": 2, "max_items": 14}
        return {**defaults, **values}

    @model_validator(mode="after")
    def _validate_content(self) -> Self:
        """Reject invalid item, locale, font, and family combinations."""
        if self.max_items < self.min_items:
            raise ValueError("max_items cannot be smaller than min_items")
        if not self.faker_locale.startswith("en_"):
            raise ValueError("ReceiptGen currently supports English locales only")

        font_fields = {
            "restaurant_font": self.restaurant_font,
            "produce_font": self.produce_font,
            "infinite_font": self.infinite_font,
        }
        allowed_fonts = {
            LayoutPreset.RESTAURANT: {"restaurant_font"},
            LayoutPreset.PRODUCE: {"produce_font"},
            LayoutPreset.INFINITE: {"infinite_font"},
        }.get(self.layout.preset, set())
        font_presets = {
            "restaurant_font": LayoutPreset.RESTAURANT,
            "produce_font": LayoutPreset.PRODUCE,
            "infinite_font": LayoutPreset.INFINITE,
        }
        for field, value in font_fields.items():
            if value is not None and field not in allowed_fonts:
                raise ValueError(f"{field} is only valid for its matching layout")
            if value is not None and value != "auto":
                choices = font_choices(font_presets[field])
                if value not in choices:
                    raise ValueError(f"{field} must be one of: {', '.join((*choices, 'auto'))}")

        if self.layout.preset is LayoutPreset.RESTAURANT_CHECK and (
            self.layout.shuffle_probability > 0
            or self.layout.include_probability < 1
            or (
                self.layout.sections is not None
                and self.layout.sections != RESTAURANT_CHECK_SECTIONS
            )
        ):
            raise ValueError("restaurant-check section order is fixed")
        if self.layout.preset is LayoutPreset.CLOSED_BILL and self.vat_rate != 0.0:
            raise ValueError("closed-bill uses a zero tax rate")
        if (
            self.layout.preset
            in {
                LayoutPreset.BBQ,
                LayoutPreset.FUEL,
                LayoutPreset.PHARMACY,
                LayoutPreset.WAREHOUSE,
                LayoutPreset.TEA_BAR,
                LayoutPreset.CANTEEN_UK,
                LayoutPreset.BIG_BOX,
                LayoutPreset.KIOSK,
                LayoutPreset.RESTAURANT_CHECK,
            }
            and self.semantic is not None
            and self.semantic.enabled
        ):
            detail = (
                "does not support semantic mode and uses its own content model"
                if self.layout.preset is LayoutPreset.RESTAURANT_CHECK
                else "uses its own content model"
            )
            raise ValueError(f"{self.layout.preset.value} {detail}")
        if self.layout.preset is LayoutPreset.INFINITE:
            width_range = self.layout.width or INFINITE_WIDTH_RANGE
            maximum_width = self.width if self.width is not None else width_range.maximum
            if maximum_width < INFINITE_MIN_WIDTH:
                raise ValueError(f"infinite layout width must be at least {INFINITE_MIN_WIDTH} px")
            if self.text_size is not None and 10 * self.text_size > maximum_width:
                raise ValueError("infinite layout text size is too large for the allowed width")
            if self.semantic is not None and self.semantic.profile_id is not None:
                raise ValueError("infinite layouts select a merchant profile per transaction")
        return self

    def sample_layout(self, rng: random.Random) -> Layout:
        """Sample one concrete layout using configured geometry overrides."""
        return self.layout.sample(
            rng, width=self.width, height=self.height, text_size=self.text_size
        )
