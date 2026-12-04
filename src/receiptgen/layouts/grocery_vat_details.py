"""Validated line and invoice details for grocery VAT invoices."""

from __future__ import annotations

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class GroceryVatItemDetails(BaseModel):
    """Pack, tax code, and optional weight shown beside one grocery item."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    pack_size: str = ""
    tax_code: str = Field(pattern=r"^(A|\*)$")
    weight_kg: float | None = Field(default=None, gt=0)
    price_per_kg: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def _validate_weight_fields(self) -> GroceryVatItemDetails:
        """Keep optional weight quantities paired with their unit price."""
        if (self.weight_kg is None) != (self.price_per_kg is None):
            raise ValueError("weight and price per kg must be provided together")
        return self


class GroceryVatBreakdown(BaseModel):
    """Gross, VAT-exclusive, and VAT amounts for one tax code."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    tax_code: str = Field(pattern=r"^(A|\*)$")
    rate: float = Field(ge=0, lt=1)
    net: float = Field(ge=0)
    vat: float = Field(ge=0)
    gross: float = Field(ge=0)

    @model_validator(mode="after")
    def _validate_totals(self) -> GroceryVatBreakdown:
        """Ensure an inclusive VAT group reconciles to cents."""
        net = Decimal(str(self.net)).quantize(Decimal("0.01"))
        vat = Decimal(str(self.vat)).quantize(Decimal("0.01"))
        gross = Decimal(str(self.gross)).quantize(Decimal("0.01"))
        if net + vat != gross:
            raise ValueError("VAT-exclusive amount and VAT must reconcile to gross")
        if self.tax_code == "*" and (self.rate != 0 or vat != 0):
            raise ValueError("tax code and VAT rate do not match")
        return self


class GroceryVatDetails(BaseModel):
    """Invoice identifiers, item tax tags, and inclusive VAT summaries."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    currency: Literal["ZAR"] = "ZAR"
    vat_number: str
    slip_number: str
    till_number: str
    cashier_id: str
    cashier: str
    tendered: float = Field(ge=0)
    change: float = Field(ge=0)
    item_details: tuple[GroceryVatItemDetails, ...]
    vat_breakdown: tuple[GroceryVatBreakdown, ...]

    @model_validator(mode="after")
    def _validate_invoice_details(self) -> GroceryVatDetails:
        """Require both tax groups and at least one printed item."""
        if not self.item_details:
            raise ValueError("a VAT invoice needs at least one item")
        if len(self.vat_breakdown) != 2 or {group.tax_code for group in self.vat_breakdown} != {
            "*",
            "A",
        }:
            raise ValueError("a VAT invoice must include both tax-code groups")
        return self
