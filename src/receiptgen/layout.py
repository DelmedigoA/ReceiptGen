"""Layout presets, section order, and randomized page settings.

A layout is sampled once and can then be reused for many invoices. The default
configuration mixes the two Israeli templates and randomizes page geometry,
text size, and section presence. :meth:`LayoutConfig.classic` preserves the
fixed 448x888 single-receipt layout. The English/US grocery, English fast-food,
and Hebrew fast-food templates are opt-in.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from enum import StrEnum
from typing import Final, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Section(StrEnum):
    """A drawing step that can appear in a receipt layout."""

    STORE = "store"
    DETAILS = "details"
    DOMAIN = "domain"
    RECEIPT_ID = "receipt_id"
    BRANCH = "branch"
    CHECKOUT = "checkout"
    DATE = "date"
    SEPARATOR = "separator"
    ITEMS = "items"
    SUMMARY = "summary"
    PAYMENT = "payment"
    FOOTER = "footer"
    BARCODE = "barcode"
    ORDER_NUMBER = "order_number"
    GRATUITY = "gratuity"
    CARD_SLIP = "card_slip"


class LayoutPreset(StrEnum):
    """Visual template used to draw sections."""

    LEGACY = "legacy"
    CLASSIC = "classic"
    THERMAL = "thermal"
    FAST_FOOD = "fast-food"
    FAST_FOOD_HEBREW = "fast-food-hebrew"
    RESTAURANT = "restaurant"
    PRODUCE = "produce"
    KIOSK = "kiosk"
    KIOSK_HEBREW = "kiosk-hebrew"


#: Section order used by the original notebook and published dataset.
LEGACY_SECTIONS: Final[tuple[Section, ...]] = (
    Section.DATE,
    Section.STORE,
    Section.DETAILS,
    Section.SEPARATOR,
    Section.ITEMS,
    Section.SUMMARY,
    Section.BARCODE,
    Section.RECEIPT_ID,
    Section.CHECKOUT,
)

#: Section order used by the original repository's single-receipt layout.
CLASSIC_SECTIONS: Final[tuple[Section, ...]] = (
    Section.STORE,
    Section.DETAILS,
    Section.DOMAIN,
    Section.RECEIPT_ID,
    Section.BRANCH,
    Section.CHECKOUT,
    Section.DATE,
    Section.SEPARATOR,
    Section.ITEMS,
    Section.SUMMARY,
    Section.BARCODE,
)

#: Section order used by the English/US thermal receipt template.
THERMAL_SECTIONS: Final[tuple[Section, ...]] = (
    Section.STORE,
    Section.DETAILS,
    Section.DATE,
    Section.BRANCH,
    Section.CHECKOUT,
    Section.RECEIPT_ID,
    Section.SEPARATOR,
    Section.ITEMS,
    Section.SUMMARY,
    Section.PAYMENT,
    Section.FOOTER,
    Section.BARCODE,
)

#: Section order used by the fast-food order receipt template.
FAST_FOOD_SECTIONS: Final[tuple[Section, ...]] = (
    Section.STORE,
    Section.DETAILS,
    Section.ORDER_NUMBER,
    Section.DATE,
    Section.ITEMS,
    Section.SUMMARY,
    Section.PAYMENT,
    Section.FOOTER,
    Section.SEPARATOR,
    Section.RECEIPT_ID,
)

#: The Hebrew fast-food layout keeps the same order and RTL paper geometry.
FAST_FOOD_HEBREW_SECTIONS: Final[tuple[Section, ...]] = FAST_FOOD_SECTIONS

#: Section order used by the unpaid table-service restaurant check.
RESTAURANT_SECTIONS: Final[tuple[Section, ...]] = (
    Section.STORE,
    Section.DETAILS,
    Section.RECEIPT_ID,
    Section.SEPARATOR,
    Section.ITEMS,
    Section.SUMMARY,
    Section.PAYMENT,
    Section.GRATUITY,
)

#: Section order for a produce-market checkout with transaction details at the foot.
PRODUCE_SECTIONS: Final[tuple[Section, ...]] = (
    Section.STORE,
    Section.DETAILS,
    Section.ITEMS,
    Section.SUMMARY,
    Section.PAYMENT,
    Section.RECEIPT_ID,
    Section.FOOTER,
)

#: Section order for a self-order kiosk ticket followed by a card terminal slip.
KIOSK_SECTIONS: Final[tuple[Section, ...]] = (
    Section.ORDER_NUMBER,
    Section.STORE,
    Section.RECEIPT_ID,
    Section.ITEMS,
    Section.SUMMARY,
    Section.PAYMENT,
    Section.CARD_SLIP,
    Section.FOOTER,
)

#: The Hebrew kiosk keeps the same order with mirrored RTL columns.
KIOSK_HEBREW_SECTIONS: Final[tuple[Section, ...]] = KIOSK_SECTIONS

#: Presets that the default random sampler may choose. English presets are opt-in.
RANDOM_PRESETS: Final[tuple[LayoutPreset, ...]] = (
    LayoutPreset.LEGACY,
    LayoutPreset.CLASSIC,
)


class IntRange(BaseModel):
    """Inclusive integer range sampled with a seeded random generator."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    minimum: int = Field(ge=1)
    maximum: int = Field(ge=1)

    @model_validator(mode="after")
    def _validate_bounds(self) -> Self:
        """Reject an inverted range."""
        if self.maximum < self.minimum:
            raise ValueError("maximum cannot be smaller than minimum")
        return self

    @classmethod
    def exact(cls, value: int) -> Self:
        """Return a range that always produces ``value``."""
        return cls(minimum=value, maximum=value)

    def sample(self, rng: random.Random) -> int:
        """Return one value from the inclusive range."""
        return rng.randint(self.minimum, self.maximum)


class Layout(BaseModel):
    """Concrete page geometry and section order for one receipt."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    preset: LayoutPreset
    width: int = Field(ge=200)
    height: int = Field(ge=200)
    text_size: int = Field(ge=6)
    sections: tuple[Section, ...]


@dataclass(frozen=True, slots=True)
class _PresetDefaults:
    """Default ranges and section order for one rendering template."""

    width: IntRange
    height: IntRange
    text_size_divisor: IntRange
    sections: tuple[Section, ...]


_PRESET_DEFAULTS: Final[dict[LayoutPreset, _PresetDefaults]] = {
    LayoutPreset.LEGACY: _PresetDefaults(
        width=IntRange(minimum=350, maximum=400),
        height=IntRange(minimum=800, maximum=1000),
        text_size_divisor=IntRange(minimum=30, maximum=35),
        sections=LEGACY_SECTIONS,
    ),
    LayoutPreset.CLASSIC: _PresetDefaults(
        width=IntRange(minimum=400, maximum=448),
        height=IntRange(minimum=800, maximum=1100),
        text_size_divisor=IntRange(minimum=30, maximum=35),
        sections=CLASSIC_SECTIONS,
    ),
    LayoutPreset.THERMAL: _PresetDefaults(
        width=IntRange(minimum=360, maximum=420),
        height=IntRange(minimum=750, maximum=1100),
        text_size_divisor=IntRange(minimum=28, maximum=32),
        sections=THERMAL_SECTIONS,
    ),
    LayoutPreset.RESTAURANT: _PresetDefaults(
        width=IntRange(minimum=370, maximum=400),
        height=IntRange.exact(750),
        text_size_divisor=IntRange.exact(20),
        sections=RESTAURANT_SECTIONS,
    ),
    LayoutPreset.PRODUCE: _PresetDefaults(
        width=IntRange(minimum=380, maximum=420),
        height=IntRange.exact(950),
        text_size_divisor=IntRange.exact(21),
        sections=PRODUCE_SECTIONS,
    ),
    LayoutPreset.FAST_FOOD: _PresetDefaults(
        width=IntRange(minimum=340, maximum=390),
        height=IntRange(minimum=750, maximum=1000),
        text_size_divisor=IntRange(minimum=21, maximum=23),
        sections=FAST_FOOD_SECTIONS,
    ),
    LayoutPreset.FAST_FOOD_HEBREW: _PresetDefaults(
        width=IntRange(minimum=340, maximum=390),
        height=IntRange(minimum=750, maximum=1000),
        text_size_divisor=IntRange(minimum=21, maximum=23),
        sections=FAST_FOOD_HEBREW_SECTIONS,
    ),
    LayoutPreset.KIOSK: _PresetDefaults(
        width=IntRange(minimum=390, maximum=430),
        height=IntRange(minimum=1000, maximum=1200),
        text_size_divisor=IntRange(minimum=26, maximum=28),
        sections=KIOSK_SECTIONS,
    ),
    LayoutPreset.KIOSK_HEBREW: _PresetDefaults(
        width=IntRange(minimum=390, maximum=430),
        height=IntRange(minimum=1000, maximum=1200),
        text_size_divisor=IntRange(minimum=26, maximum=28),
        sections=KIOSK_HEBREW_SECTIONS,
    ),
}


class LayoutConfig(BaseModel):
    """Rules for sampling concrete layouts.

    With no overrides, a random Israeli preset is chosen and every receipt gets
    a realistic page size and text size. Pass :meth:`classic` for the exact
    448x888 layout, :meth:`legacy` for the randomized notebook template only,
    :meth:`thermal` for US grocery, or :meth:`fast_food` for fast food.

    Attributes:
        preset: Template to use. ``None`` chooses one of the Israeli presets at
            random per layout.
        width: Canvas width range; ``None`` uses the preset's range.
        height: Initial canvas height range; ``None`` uses the preset's range.
        text_size_divisor: Text size is ``width // divisor``; ``None`` uses the
            preset's range.
        sections: Drawing order; ``None`` uses the preset's default order.
        shuffle_probability: Chance of shuffling the section order per layout.
        include_probability: Chance of keeping each section per layout.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    preset: LayoutPreset | None = None
    width: IntRange | None = None
    height: IntRange | None = None
    text_size_divisor: IntRange | None = None
    sections: tuple[Section, ...] | None = None
    shuffle_probability: float = Field(default=0.0, ge=0.0, le=1.0)
    include_probability: float = Field(default=1.0, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def _validate_layout(self) -> Self:
        """Reject empty or duplicate overrides and unusable geometry."""
        if self.sections is not None:
            if not self.sections:
                raise ValueError("layout needs at least one section")
            if len(set(self.sections)) != len(self.sections):
                raise ValueError("layout sections must be unique")
        if self.width is not None and self.width.minimum < 200:
            raise ValueError("layout width must be at least 200 px")
        if self.height is not None and self.height.minimum < 200:
            raise ValueError("layout height must be at least 200 px")
        if self.text_size_divisor is not None and self.text_size_divisor.minimum < 10:
            raise ValueError("text size divisor must be at least 10")
        return self

    @classmethod
    def classic(cls) -> Self:
        """Return the fixed 448x888 layout from the single-receipt design."""
        return cls(
            preset=LayoutPreset.CLASSIC,
            width=IntRange.exact(448),
            height=IntRange.exact(888),
            text_size_divisor=IntRange.exact(32),
        )

    @classmethod
    def legacy(cls) -> Self:
        """Return the randomized notebook template only."""
        return cls(preset=LayoutPreset.LEGACY)

    @classmethod
    def thermal(cls) -> Self:
        """Return the English/US thermal receipt template only."""
        return cls(preset=LayoutPreset.THERMAL)

    @classmethod
    def fast_food(cls) -> Self:
        """Return the English/US fast-food order receipt template."""
        return cls(preset=LayoutPreset.FAST_FOOD)

    @classmethod
    def fast_food_hebrew(cls) -> Self:
        """Return the Hebrew RTL fast-food order receipt template."""
        return cls(preset=LayoutPreset.FAST_FOOD_HEBREW)

    @classmethod
    def restaurant(cls) -> Self:
        """Return the English/US table-service restaurant check."""
        return cls(preset=LayoutPreset.RESTAURANT)

    @classmethod
    def produce(cls) -> Self:
        """Return the English/US produce-market checkout."""
        return cls(preset=LayoutPreset.PRODUCE)

    @classmethod
    def kiosk(cls) -> Self:
        """Return the English self-order kiosk ticket and card slip."""
        return cls(preset=LayoutPreset.KIOSK)

    @classmethod
    def kiosk_hebrew(cls) -> Self:
        """Return the Hebrew RTL self-order kiosk ticket and card slip."""
        return cls(preset=LayoutPreset.KIOSK_HEBREW)

    def sample(
        self,
        rng: random.Random,
        *,
        width: int | None = None,
        height: int | None = None,
        text_size: int | None = None,
    ) -> Layout:
        """Sample one concrete layout, applying explicit overrides last."""
        preset = self.preset if self.preset is not None else rng.choice(RANDOM_PRESETS)
        defaults = _PRESET_DEFAULTS[preset]
        width_range = self.width or defaults.width
        height_range = self.height or defaults.height
        divisor_range = self.text_size_divisor or defaults.text_size_divisor
        sections_source = self.sections if self.sections is not None else defaults.sections

        sampled_width = width_range.sample(rng) if width is None else width
        sampled_height = height_range.sample(rng) if height is None else height
        if text_size is None:
            sampled_text_size = max(6, sampled_width // divisor_range.sample(rng))
        else:
            sampled_text_size = text_size

        sections = list(sections_source)
        if self.shuffle_probability > 0 and rng.random() < self.shuffle_probability:
            rng.shuffle(sections)
        if self.include_probability < 1:
            sections = [section for section in sections if rng.random() < self.include_probability]

        return Layout(
            preset=preset,
            width=sampled_width,
            height=sampled_height,
            text_size=sampled_text_size,
            sections=tuple(sections),
        )
