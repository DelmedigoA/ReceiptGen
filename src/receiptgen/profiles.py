"""Bundled merchant profiles for coherent, opt-in receipt transactions.

A profile binds one fictional merchant to its contact details, tax rate, menu,
and combo rules. Profiles are data, not code, so a new merchant family only
needs a ``profiles.json`` resource and no renderer changes.
"""

from __future__ import annotations

import json
from functools import cache
from typing import Final, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .layout import LayoutPreset
from .resources import language_dir


class MenuProduct(BaseModel):
    """One menu entry with a stable identity and price in integer cents."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str = Field(min_length=1)
    price_cents: int = Field(gt=0)
    weighed: bool = False
    produce: bool = False


class ModifierOption(BaseModel):
    """An optional modifier charged per parent unit, or included when zero."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str = Field(min_length=1)
    price_cents: int = Field(ge=0)


class ComboRule(BaseModel):
    """A priced parent product whose listed components are included."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    parent: str
    components: tuple[str, ...] = ()
    upgrades: tuple[ModifierOption, ...] = ()


class MarketHours(BaseModel):
    """Inclusive opening hour and exclusive closing hour, in local time."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    opens: int = Field(ge=0, le=23)
    closes: int = Field(ge=1, le=23)

    @model_validator(mode="after")
    def _check_hours(self) -> Self:
        """Reject overnight or empty ranges for the produce market."""
        if self.opens >= self.closes:
            raise ValueError("market opening must precede closing")
        return self


class MerchantProfile(BaseModel):
    """A fully coherent fictional merchant and its menu."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    profile_id: str = Field(min_length=1)
    store: str = Field(min_length=1)
    phone: str = Field(min_length=1)
    fax: str = Field(min_length=1)
    address: str = Field(min_length=1)
    email: str = Field(min_length=1)
    domain: str = Field(min_length=1)
    branch: str = Field(min_length=1)
    checkout: str = Field(min_length=1)
    vat_rate_bp: int = Field(ge=0, lt=10_000)
    default_price_bounds_cents: tuple[int, int]
    products: tuple[MenuProduct, ...]
    combos: tuple[ComboRule, ...] = ()
    hours: MarketHours | None = None

    @model_validator(mode="after")
    def _check_profile(self) -> Self:
        """Reject inverted price bounds and combos with unknown products."""
        lower, upper = self.default_price_bounds_cents
        if lower > upper:
            raise ValueError("default_price_bounds_cents must be ascending")
        names = {product.name for product in self.products}
        for combo in self.combos:
            if combo.parent not in names:
                raise ValueError(f"combo parent {combo.parent!r} is not on the menu")
            for component in combo.components:
                if component not in names:
                    raise ValueError(f"combo component {component!r} is not on the menu")
        return self


class _ProfilesFile(BaseModel):
    """Validation wrapper for one profiles.json resource."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    profiles: tuple[MerchantProfile, ...]


_PRESET_RESOURCES: Final[dict[LayoutPreset, str]] = {
    LayoutPreset.LEGACY: "hebrew",
    LayoutPreset.CLASSIC: "hebrew",
    LayoutPreset.THERMAL: "english",
    LayoutPreset.FAST_FOOD: "english/fast_food",
    LayoutPreset.RESTAURANT: "english/restaurant",
    LayoutPreset.PRODUCE: "english/produce",
}


@cache
def load_profiles(resource: str) -> tuple[MerchantProfile, ...]:
    """Load and validate the cached profile library for one resource folder.

    Args:
        resource: Folder name below ``resources/``, such as ``english/fast_food``.

    Returns:
        The validated profiles in file order.

    Raises:
        FileNotFoundError: If the folder has no ``profiles.json``.
        ValueError: If the file is empty or repeats a profile id.
    """
    path = language_dir(resource) / "profiles.json"
    profiles = _ProfilesFile.model_validate(json.loads(path.read_text(encoding="utf-8"))).profiles
    if not profiles:
        raise ValueError(f"no merchant profiles in {path}")
    ids = tuple(profile.profile_id for profile in profiles)
    if len(set(ids)) != len(ids):
        raise ValueError(f"duplicate merchant profile id in {path}")
    return profiles


def profiles_for_preset(preset: LayoutPreset) -> tuple[MerchantProfile, ...]:
    """Return the profile library that matches a layout preset."""
    profiles = load_profiles(_PRESET_RESOURCES[preset])
    if preset is LayoutPreset.PRODUCE:
        for profile in profiles:
            product_types = {(product.produce, product.weighed) for product in profile.products}
            if (
                profile.hours is None
                or profile.combos
                or product_types != {(True, True), (True, False), (False, False)}
            ):
                raise ValueError(
                    f"produce profile {profile.profile_id!r} needs market hours, "
                    "weighed and unit produce, unit staples, and no combos"
                )
    return profiles
