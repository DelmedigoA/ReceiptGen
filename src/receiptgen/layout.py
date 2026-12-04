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
from typing import Final, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

INFINITE_MIN_WIDTH: Final = 300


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
    SETTLED_TICKET = "settled-ticket"
    SPLIT_SEAT = "split-seat"
    GROCERY_VAT = "grocery-vat"
    CAFE_NOTE = "cafe-note"
    CLOSED_BILL = "closed-bill"
    CAFE = "cafe"
    TEA_BAR = "tea-bar"
    COMALITO = "comalito"
    TABLE_SERVICE = "table-service"
    RESTAURANT_CHECK = "restaurant-check"
    RESTAURANT_CHECK_HEBREW = "restaurant-check-hebrew"
    RETAIL = "retail"
    CANTEEN_UK = "canteen-uk"
    BIG_BOX = "big-box"
    KIOSK = "kiosk"
    KIOSK_HEBREW = "kiosk-hebrew"
    PRODUCE = "produce"
    INFINITE = "infinite"


BILINGUAL_RECEIPT_PRESETS: Final = (
    LayoutPreset.SETTLED_TICKET,
    LayoutPreset.SPLIT_SEAT,
    LayoutPreset.GROCERY_VAT,
    LayoutPreset.CAFE_NOTE,
    LayoutPreset.CLOSED_BILL,
    LayoutPreset.CAFE,
)

CAMERA_PRESETS: Final = (
    LayoutPreset.FAST_FOOD,
    LayoutPreset.FAST_FOOD_HEBREW,
    LayoutPreset.SETTLED_TICKET,
    LayoutPreset.CLOSED_BILL,
    LayoutPreset.RETAIL,
    LayoutPreset.CANTEEN_UK,
    LayoutPreset.BIG_BOX,
    LayoutPreset.KIOSK,
    LayoutPreset.KIOSK_HEBREW,
)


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

#: Section order used by a settled restaurant ticket.
SETTLED_TICKET_SECTIONS: Final[tuple[Section, ...]] = (
    Section.STORE,
    Section.DETAILS,
    Section.ORDER_NUMBER,
    Section.SEPARATOR,
    Section.ITEMS,
    Section.SUMMARY,
    Section.PAYMENT,
    Section.FOOTER,
)

CAFE_SECTIONS: Final[tuple[Section, ...]] = (
    Section.STORE,
    Section.DETAILS,
    Section.RECEIPT_ID,
    Section.DATE,
    Section.SEPARATOR,
    Section.ITEMS,
    Section.SUMMARY,
    Section.PAYMENT,
    Section.FOOTER,
)

#: Singapore tea-bar ticket: queue number, POS metadata, item table, GST totals.
TEA_BAR_SECTIONS: Final[tuple[Section, ...]] = (
    Section.STORE,
    Section.ORDER_NUMBER,
    Section.DETAILS,
    Section.ITEMS,
    Section.SUMMARY,
    Section.PAYMENT,
    Section.FOOTER,
)

#: Paid restaurant check with a centered mark, table details, and discount summary.
TABLE_SERVICE_SECTIONS: Final[tuple[Section, ...]] = (
    Section.STORE,
    Section.DETAILS,
    Section.ORDER_NUMBER,
    Section.RECEIPT_ID,
    Section.DATE,
    Section.SEPARATOR,
    Section.ITEMS,
    Section.SUMMARY,
    Section.PAYMENT,
    Section.FOOTER,
)

_CHECKOUT_SECTIONS: Final = (
    Section.STORE,
    Section.DETAILS,
    Section.ITEMS,
    Section.SUMMARY,
    Section.PAYMENT,
    Section.FOOTER,
)
_CHECK_SECTIONS: Final = (
    Section.STORE,
    Section.DETAILS,
    Section.ITEMS,
    Section.SUMMARY,
    Section.FOOTER,
)

#: Section order for a paid restaurant check with a handwritten tip and signature.
RESTAURANT_CHECK_SECTIONS: Final[tuple[Section, ...]] = (
    Section.STORE,
    Section.DETAILS,
    Section.RECEIPT_ID,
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

#: General merchandise checkout with a card block and transaction barcode.
RETAIL_SECTIONS: Final[tuple[Section, ...]] = (
    Section.STORE,
    Section.DETAILS,
    Section.RECEIPT_ID,
    Section.ITEMS,
    Section.SUMMARY,
    Section.PAYMENT,
    Section.BARCODE,
    Section.DATE,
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

#: Section order for a big-box cash sale with a gift-card activation.
BIG_BOX_SECTIONS: Final[tuple[Section, ...]] = (
    Section.RECEIPT_ID,
    Section.STORE,
    Section.DETAILS,
    Section.ITEMS,
    Section.SUMMARY,
    Section.PAYMENT,
    Section.BARCODE,
    Section.DATE,
    Section.FOOTER,
)

#: Paid UK canteen receipt with an explicit VAT breakdown and tender footer.
CANTEEN_UK_SECTIONS: Final[tuple[Section, ...]] = (
    Section.STORE,
    Section.DETAILS,
    Section.ITEMS,
    Section.SUMMARY,
    Section.PAYMENT,
    Section.RECEIPT_ID,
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


INFINITE_WIDTH_RANGE: Final = IntRange(minimum=340, maximum=448)


class Layout(BaseModel):
    """Concrete page geometry and section order for one receipt."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    preset: LayoutPreset
    width: int = Field(ge=200)
    height: int = Field(ge=200)
    text_size: int = Field(ge=6)
    sections: tuple[Section, ...]


class InfiniteLayout(Layout):
    """Concrete, reusable design and transaction context for an infinite receipt."""

    width: int = Field(ge=INFINITE_MIN_WIDTH)
    transaction_preset: LayoutPreset
    language: Literal["english", "hebrew"]
    header_style: Literal["classic", "thermal", "produce", "fast_food", "restaurant"]
    items_style: Literal["legacy", "classic", "thermal", "produce", "fast_food", "restaurant"]
    totals_style: Literal["classic", "thermal", "produce", "fast_food", "restaurant"]
    spacing: Literal["tight", "regular", "airy"]
    rule_style: Literal["dashed", "solid", "double"]
    font_index: int = Field(ge=0, le=2)

    @model_validator(mode="after")
    def _validate_infinite_design(self) -> Self:
        """Require a complete section order supported by the transaction."""
        if self.preset is not LayoutPreset.INFINITE:
            raise ValueError("an infinite layout must use the infinite preset")
        if self.text_size > self.width // 10:
            raise ValueError("infinite layout text size cannot exceed one tenth of its width")
        language_by_preset = {
            LayoutPreset.LEGACY: "hebrew",
            LayoutPreset.CLASSIC: "hebrew",
            LayoutPreset.FAST_FOOD_HEBREW: "hebrew",
            LayoutPreset.THERMAL: "english",
            LayoutPreset.FAST_FOOD: "english",
            LayoutPreset.RESTAURANT: "english",
            LayoutPreset.PRODUCE: "english",
        }
        if self.transaction_preset is LayoutPreset.INFINITE:
            raise ValueError("infinite cannot be a transaction preset")
        if language_by_preset.get(self.transaction_preset) != self.language:
            raise ValueError("transaction preset and language are incompatible")
        sections = self.sections
        if not sections or len(sections) != len(set(sections)):
            raise ValueError("infinite layout sections must be nonempty and unique")
        if any(
            section not in _infinite_allowed_sections(self.transaction_preset)
            for section in sections
        ):
            raise ValueError("layout contains a section unsupported by its transaction")
        if not {
            Section.STORE,
            Section.DATE,
            Section.RECEIPT_ID,
            Section.ITEMS,
            Section.SUMMARY,
        }.issubset(sections):
            raise ValueError("infinite layouts require store, date, receipt ID, items, and summary")
        if sections.index(Section.ITEMS) > sections.index(Section.SUMMARY):
            raise ValueError("items must precede summary")
        if sections.index(Section.STORE) > sections.index(Section.ITEMS):
            raise ValueError("store must precede items")
        payment_supported = self.transaction_preset not in (
            LayoutPreset.LEGACY,
            LayoutPreset.CLASSIC,
        )
        payment_required = payment_supported
        if Section.PAYMENT in sections and not payment_supported:
            raise ValueError("payment is not available for Hebrew retail transactions")
        if payment_required and Section.PAYMENT not in sections:
            raise ValueError("this transaction requires a payment section")
        if Section.PAYMENT in sections and sections.index(Section.SUMMARY) > sections.index(
            Section.PAYMENT
        ):
            raise ValueError("payment must follow summary")
        if Section.FOOTER in sections and sections[-1] is not Section.FOOTER:
            raise ValueError("footer must be the final section")
        if self.transaction_preset is LayoutPreset.RESTAURANT and Section.DETAILS not in sections:
            raise ValueError("a restaurant check needs its table and server details")
        fast_food = self.transaction_preset in (
            LayoutPreset.FAST_FOOD,
            LayoutPreset.FAST_FOOD_HEBREW,
        )
        if (Section.ORDER_NUMBER in sections) != fast_food:
            raise ValueError("order number is required only for fast-food transactions")
        if fast_food and sections.index(Section.ORDER_NUMBER) > sections.index(Section.ITEMS):
            raise ValueError("fast-food order number must appear before items")
        if Section.GRATUITY in sections:
            if self.transaction_preset is not LayoutPreset.RESTAURANT:
                raise ValueError("gratuity is only available for restaurant transactions")
            if Section.PAYMENT not in sections or sections.index(Section.GRATUITY) < sections.index(
                Section.PAYMENT
            ):
                raise ValueError("gratuity must follow payment")
        return self


def _infinite_allowed_sections(preset: LayoutPreset) -> tuple[Section, ...]:
    """Return the drawing handlers available for a transaction preset."""
    common = (Section.STORE, Section.DETAILS, Section.ITEMS, Section.SUMMARY, Section.PAYMENT)
    if preset in (LayoutPreset.LEGACY, LayoutPreset.CLASSIC, LayoutPreset.THERMAL):
        transaction_sections = (
            tuple(section for section in common if section is not Section.PAYMENT)
            if preset in (LayoutPreset.LEGACY, LayoutPreset.CLASSIC)
            else common
        )
        return (
            *transaction_sections,
            Section.DOMAIN,
            Section.RECEIPT_ID,
            Section.BRANCH,
            Section.CHECKOUT,
            Section.DATE,
            Section.SEPARATOR,
            Section.FOOTER,
            Section.BARCODE,
        )
    if preset in (LayoutPreset.FAST_FOOD, LayoutPreset.FAST_FOOD_HEBREW):
        return (
            *common,
            Section.ORDER_NUMBER,
            Section.DATE,
            Section.FOOTER,
            Section.SEPARATOR,
            Section.RECEIPT_ID,
        )
    if preset is LayoutPreset.RESTAURANT:
        return (*common, Section.RECEIPT_ID, Section.DATE, Section.SEPARATOR, Section.GRATUITY)
    if preset is LayoutPreset.PRODUCE:
        return (*common, Section.RECEIPT_ID, Section.DATE, Section.FOOTER)
    raise ValueError("infinite requires a supported transaction preset")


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
    LayoutPreset.SETTLED_TICKET: _PresetDefaults(
        width=IntRange.exact(420),
        height=IntRange.exact(620),
        text_size_divisor=IntRange.exact(24),
        sections=SETTLED_TICKET_SECTIONS,
    ),
    LayoutPreset.SPLIT_SEAT: _PresetDefaults(
        width=IntRange.exact(500),
        height=IntRange.exact(1040),
        text_size_divisor=IntRange.exact(27),
        sections=_CHECK_SECTIONS,
    ),
    LayoutPreset.GROCERY_VAT: _PresetDefaults(
        width=IntRange.exact(398),
        height=IntRange.exact(920),
        text_size_divisor=IntRange.exact(21),
        sections=_CHECKOUT_SECTIONS,
    ),
    LayoutPreset.CAFE_NOTE: _PresetDefaults(
        width=IntRange.exact(504),
        height=IntRange.exact(750),
        text_size_divisor=IntRange.exact(26),
        sections=_CHECK_SECTIONS,
    ),
    LayoutPreset.CLOSED_BILL: _PresetDefaults(
        width=IntRange.exact(620),
        height=IntRange.exact(800),
        text_size_divisor=IntRange.exact(24),
        sections=_CHECKOUT_SECTIONS,
    ),
    LayoutPreset.CAFE: _PresetDefaults(
        width=IntRange.exact(735),
        height=IntRange.exact(1346),
        text_size_divisor=IntRange.exact(24),
        sections=CAFE_SECTIONS,
    ),
    LayoutPreset.TEA_BAR: _PresetDefaults(
        width=IntRange.exact(530),
        height=IntRange.exact(1105),
        text_size_divisor=IntRange.exact(25),
        sections=TEA_BAR_SECTIONS,
    ),
    LayoutPreset.COMALITO: _PresetDefaults(
        width=IntRange.exact(392),
        height=IntRange.exact(947),
        text_size_divisor=IntRange.exact(18),
        sections=RESTAURANT_SECTIONS,
    ),
    LayoutPreset.TABLE_SERVICE: _PresetDefaults(
        width=IntRange.exact(530),
        height=IntRange.exact(1050),
        text_size_divisor=IntRange.exact(26),
        sections=TABLE_SERVICE_SECTIONS,
    ),
    LayoutPreset.RESTAURANT_CHECK: _PresetDefaults(
        width=IntRange.exact(660),
        height=IntRange.exact(1260),
        text_size_divisor=IntRange.exact(30),
        sections=RESTAURANT_CHECK_SECTIONS,
    ),
    LayoutPreset.RESTAURANT_CHECK_HEBREW: _PresetDefaults(
        width=IntRange.exact(660),
        height=IntRange.exact(1260),
        text_size_divisor=IntRange.exact(30),
        sections=RESTAURANT_CHECK_SECTIONS,
    ),
    LayoutPreset.PRODUCE: _PresetDefaults(
        width=IntRange(minimum=380, maximum=420),
        height=IntRange.exact(950),
        text_size_divisor=IntRange.exact(21),
        sections=PRODUCE_SECTIONS,
    ),
    LayoutPreset.CANTEEN_UK: _PresetDefaults(
        width=IntRange(minimum=375, maximum=397),
        height=IntRange.exact(750),
        text_size_divisor=IntRange.exact(23),
        sections=CANTEEN_UK_SECTIONS,
    ),
    LayoutPreset.BIG_BOX: _PresetDefaults(
        width=IntRange(minimum=380, maximum=420),
        height=IntRange.exact(780),
        text_size_divisor=IntRange.exact(25),
        sections=BIG_BOX_SECTIONS,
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
    LayoutPreset.RETAIL: _PresetDefaults(
        width=IntRange.exact(400),
        height=IntRange.exact(750),
        text_size_divisor=IntRange.exact(25),
        sections=RETAIL_SECTIONS,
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
        infinite_language: Pin the infinite preset to one language. ``None``
            samples from the existing English and Hebrew transaction types.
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
    infinite_language: Literal["english", "hebrew"] | None = None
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
        if self.infinite_language is not None and self.preset is not LayoutPreset.INFINITE:
            raise ValueError("infinite_language is only valid for the infinite preset")
        if (
            self.preset is LayoutPreset.INFINITE
            and self.width is not None
            and self.width.minimum < INFINITE_MIN_WIDTH
        ):
            raise ValueError(f"infinite layout width must be at least {INFINITE_MIN_WIDTH} px")
        if self.preset is LayoutPreset.INFINITE and (
            self.sections is not None
            or self.shuffle_probability > 0
            or self.include_probability < 1
        ):
            raise ValueError("infinite layouts sample their own compatible sections")
        return self

    @classmethod
    def infinite(cls, *, language: Literal["english", "hebrew"] | None = None) -> Self:
        """Return a cross-family design sampler for English and Hebrew receipts."""
        return cls(preset=LayoutPreset.INFINITE, infinite_language=language)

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
    def settled_ticket(cls) -> Self:
        """Return the bilingual settled restaurant-ticket layout."""
        return cls(preset=LayoutPreset.SETTLED_TICKET)

    @classmethod
    def split_seat(cls) -> Self:
        """Return a restaurant check itemized by guest seat."""
        return cls(preset=LayoutPreset.SPLIT_SEAT)

    @classmethod
    def grocery_vat(cls) -> Self:
        """Return the grocery receipt with a separate VAT invoice table."""
        return cls(preset=LayoutPreset.GROCERY_VAT)

    @classmethod
    def cafe_note(cls) -> Self:
        """Return the compact French café check."""
        return cls(preset=LayoutPreset.CAFE_NOTE)

    @classmethod
    def closed_bill(cls) -> Self:
        """Return the Indonesian cash-paid crêperie bill."""
        return cls(preset=LayoutPreset.CLOSED_BILL)

    @classmethod
    def cafe(cls) -> Self:
        """Return the dense English/ Hebrew café POS receipt layout."""
        return cls(preset=LayoutPreset.CAFE)

    @classmethod
    def tea_bar(cls) -> Self:
        """Return the English/Hebrew tea-bar queue-ticket layout."""
        return cls(preset=LayoutPreset.TEA_BAR)

    @classmethod
    def comalito(cls) -> Self:
        """Return the fictional Comalito dine-in receipt layout."""
        return cls(preset=LayoutPreset.COMALITO)

    @classmethod
    def table_service(cls) -> Self:
        """Return the bilingual discounted table-service receipt layout."""
        return cls(preset=LayoutPreset.TABLE_SERVICE)

    @classmethod
    def restaurant_check(cls) -> Self:
        """Return the English/US paid table-service check."""
        return cls(preset=LayoutPreset.RESTAURANT_CHECK)

    @classmethod
    def restaurant_check_hebrew(cls) -> Self:
        """Return the Hebrew RTL paid table-service check."""
        return cls(preset=LayoutPreset.RESTAURANT_CHECK_HEBREW)

    @classmethod
    def canteen_uk(cls) -> Self:
        """Return the paid UK canteen layout."""
        return cls(preset=LayoutPreset.CANTEEN_UK)

    @classmethod
    def produce(cls) -> Self:
        """Return the English/US produce-market checkout."""
        return cls(preset=LayoutPreset.PRODUCE)

    @classmethod
    def retail(cls) -> Self:
        """Opt into the bilingual general merchandise checkout layout."""
        return cls(preset=LayoutPreset.RETAIL)

    @classmethod
    def big_box(cls) -> Self:
        """Return the English/US big-box gift-card checkout."""
        return cls(preset=LayoutPreset.BIG_BOX)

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
        if self.preset is LayoutPreset.INFINITE:
            return self._sample_infinite(rng, width=width, height=height, text_size=text_size)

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

    def _sample_infinite(
        self,
        rng: random.Random,
        *,
        width: int | None,
        height: int | None,
        text_size: int | None,
    ) -> InfiniteLayout:
        """Sample transaction context, compatible sections, and reusable styles."""
        seed = rng.getrandbits(128)
        language_presets = {
            "english": (
                LayoutPreset.THERMAL,
                LayoutPreset.FAST_FOOD,
                LayoutPreset.RESTAURANT,
                LayoutPreset.PRODUCE,
            ),
            "hebrew": (
                LayoutPreset.LEGACY,
                LayoutPreset.CLASSIC,
                LayoutPreset.FAST_FOOD_HEBREW,
            ),
        }
        languages = (
            (self.infinite_language,)
            if self.infinite_language is not None
            else ("english", "hebrew")
        )
        pairs = tuple(
            (language, preset) for language in languages for preset in language_presets[language]
        )
        transaction_rng = _derived_rng(seed, "transaction")
        language, transaction_preset = transaction_rng.choice(pairs)

        if width is None:
            width_range = self.width or INFINITE_WIDTH_RANGE
            minimum = max(width_range.minimum, 10 * (text_size or 0))
            if minimum > width_range.maximum:
                raise ValueError("infinite layout text size is too large for the width range")
            sampled_width = _derived_rng(seed, "width").randint(minimum, width_range.maximum)
        else:
            sampled_width = width
        sampled_height = (
            height
            if height is not None
            else self.height.sample(_derived_rng(seed, "height"))
            if self.height is not None
            else _derived_rng(seed, "height").randint(780, 1100)
        )
        sampled_text_size = (
            text_size
            if text_size is not None
            else max(
                8,
                sampled_width
                // _derived_rng(seed, "text-size").randint(
                    self.text_size_divisor.minimum, self.text_size_divisor.maximum
                )
                if self.text_size_divisor is not None
                else sampled_width // _derived_rng(seed, "text-size").randint(22, 33),
            )
        )
        section_rng = _derived_rng(seed, "sections")
        sections = _sample_infinite_sections(transaction_preset, section_rng)
        header_styles = ("classic", "thermal", "produce", "fast_food", "restaurant")
        item_styles = ("legacy", "classic", "thermal", "produce", "fast_food", "restaurant")
        total_styles = ("classic", "thermal", "produce", "fast_food", "restaurant")
        return InfiniteLayout(
            preset=LayoutPreset.INFINITE,
            transaction_preset=transaction_preset,
            language=language,
            width=sampled_width,
            height=sampled_height,
            text_size=sampled_text_size,
            sections=sections,
            header_style=_derived_rng(seed, "header").choice(header_styles),
            items_style=_derived_rng(seed, "items").choice(item_styles),
            totals_style=_derived_rng(seed, "totals").choice(total_styles),
            spacing=_derived_rng(seed, "spacing").choice(("tight", "regular", "airy")),
            rule_style=_derived_rng(seed, "rule").choice(("dashed", "solid", "double")),
            font_index=_derived_rng(seed, "font").randrange(3),
        )


def _derived_rng(seed: int, stage: str) -> random.Random:
    """Create a stable random stream independent of other layout choices."""
    return random.Random(f"{seed}:infinite:{stage}")


def _sample_infinite_sections(preset: LayoutPreset, rng: random.Random) -> tuple[Section, ...]:
    """Sample an ordered, transaction-safe set of optional sections."""
    allowlist = set(_infinite_allowed_sections(preset))
    optional = [
        section
        for section in (
            Section.DETAILS,
            Section.DOMAIN,
            Section.BRANCH,
            Section.CHECKOUT,
            Section.SEPARATOR,
            Section.FOOTER,
            Section.BARCODE,
        )
        if section in allowlist and rng.random() < 0.52
    ]
    if preset is LayoutPreset.RESTAURANT and Section.DETAILS not in optional:
        optional.append(Section.DETAILS)
    if preset in (LayoutPreset.FAST_FOOD, LayoutPreset.FAST_FOOD_HEBREW):
        optional.append(Section.ORDER_NUMBER)
    payment_required = preset not in (LayoutPreset.LEGACY, LayoutPreset.CLASSIC)
    if payment_required:
        optional.append(Section.PAYMENT)
    if preset is LayoutPreset.RESTAURANT and rng.random() < 0.58:
        optional.append(Section.GRATUITY)

    after_items = []
    before_store = []
    after_store = []
    if rng.random() < 0.5:
        before_store.append(Section.DATE)
    else:
        after_store.append(Section.DATE)
    receipt_position = before_store if rng.random() < 0.5 else after_items
    receipt_position.append(Section.RECEIPT_ID)
    if preset in (LayoutPreset.FAST_FOOD, LayoutPreset.FAST_FOOD_HEBREW):
        pickup_position = before_store if rng.random() < 0.5 else after_store
        pickup_position.append(Section.ORDER_NUMBER)
    for section in optional:
        if section in (
            Section.DETAILS,
            Section.DOMAIN,
            Section.BRANCH,
            Section.CHECKOUT,
        ):
            after_store.append(section)
        elif section is Section.ORDER_NUMBER:
            continue
        elif section is Section.SEPARATOR:
            after_items.append(section)
        else:
            after_items.append(section)
    rng.shuffle(before_store)
    rng.shuffle(after_store)
    rng.shuffle(after_items)
    sections = [
        *before_store,
        Section.STORE,
        *after_store,
        Section.ITEMS,
        Section.SUMMARY,
        *after_items,
    ]
    if Section.PAYMENT in sections and Section.GRATUITY in sections:
        sections.remove(Section.GRATUITY)
        sections.insert(sections.index(Section.PAYMENT) + 1, Section.GRATUITY)
    if Section.FOOTER in sections:
        sections.remove(Section.FOOTER)
        sections.append(Section.FOOTER)
    return tuple(sections)
