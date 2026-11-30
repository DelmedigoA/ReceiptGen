"""Validated settings for receipt generation and scanner noise."""

from __future__ import annotations

import random
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .layout import Layout, LayoutConfig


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
            excluded so a row cannot overflow the page.
        min_items: Fewest line items on a receipt.
        max_items: Most line items on a receipt.
        vat_rate: VAT rate added to the item subtotal.
        barcode_width: Rendered barcode width, clamped to the canvas width.
        noise: Scanner-noise settings.
        rotation: 2D and perspective rotation settings.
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

    @model_validator(mode="after")
    def _validate_item_range(self) -> Self:
        """Reject an inverted item range with an actionable message."""
        if self.max_items < self.min_items:
            raise ValueError("max_items cannot be smaller than min_items")
        return self

    def sample_layout(self, rng: random.Random) -> Layout:
        """Sample a concrete layout using this configuration's overrides."""
        return self.layout.sample(
            rng,
            width=self.width,
            height=self.height,
            text_size=self.text_size,
        )
