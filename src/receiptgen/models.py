"""Domain models for generated receipt data and rendered files."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from PIL import Image
from pydantic import BaseModel, ConfigDict, Field, SerializerFunctionWrapHandler, model_serializer

from .layout import Layout

_RGB_FORMATS = frozenset({"JPEG", "PDF"})


class ItemModifier(BaseModel):
    """An indented item row with an optional charge for the parent quantity."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str
    total: float | None = Field(default=None, ge=0)


class LineItem(BaseModel):
    """One product row and the values used to calculate its total.

    Attributes:
        code: Product barcode/identifier.
        name: Product name as printed.
        quantity: Number of units or weight in the receipt's local unit.
        unit_price: Price per unit of quantity.
        total: Base row total, equal to ``quantity * unit_price`` rounded to cents.
        weighed: Whether the row is priced by weight.
        weighed_price: Price per unit of weight shown on weighed rows; ``None`` for
            unit-priced rows.
        modifiers: Child rows printed separately with their own optional charges.
        category: Produce or staple classification used by the produce preset.
        weight_unit: Explicit weight unit recorded by the produce preset.
    """

    model_config = ConfigDict(frozen=True)

    code: str
    name: str
    quantity: float = Field(gt=0)
    unit_price: float = Field(ge=0)
    total: float = Field(ge=0)
    weighed: bool = True
    weighed_price: float | None = Field(default=None, ge=0)
    modifiers: tuple[ItemModifier, ...] = ()
    category: Literal["produce", "staple"] | None = None
    weight_unit: Literal["lb"] | None = None

    @model_serializer(mode="wrap")
    def _serialize(self, handler: SerializerFunctionWrapHandler):  # noqa: ANN202
        """Omit fields that the line item does not use."""
        data = handler(self)
        if not self.modifiers:
            data.pop("modifiers", None)
        if self.category is None:
            data.pop("category", None)
        if self.weight_unit is None:
            data.pop("weight_unit", None)
        return data


class GratuitySuggestion(BaseModel):
    """One optional restaurant tip in percent, with the resulting total."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    rate: int = Field(gt=0)
    tip: float = Field(ge=0)
    total: float = Field(ge=0)


class RestaurantCheck(BaseModel):
    """Dining-room fields printed on an unpaid table-service check."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    server: str
    table: str
    suggested_gratuity: tuple[GratuitySuggestion, ...]


class ProduceCheckout(BaseModel):
    """The market hours and cash reconciliation printed on a produce receipt."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    profile_id: str
    hours: str
    item_count: int = Field(ge=1)
    cashier: str | None = None
    cash_tendered: float = Field(ge=0)
    change: float = Field(ge=0)


class KioskCheck(BaseModel):
    """Self-order kiosk details and the card terminal slip printed beneath them.

    Attributes:
        buzz_number: Customer-facing queue number shown at the top.
        order_type: ``TO STAY``/``TAKE AWAY`` (or the localized equivalent).
        kiosk_ref: Kiosk transaction reference.
        card_brand: Card network printed on the terminal slip.
        card_last4: Last four digits of the masked card number.
        approval: Terminal approval code.
        merchant_id: Merchant identifier assigned by the acquirer.
        terminal_id: Payment terminal identifier.
        transaction_type: Terminal transaction description.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    buzz_number: str
    order_type: str
    kiosk_ref: str
    card_brand: str
    card_last4: str
    approval: str
    merchant_id: str
    terminal_id: str
    transaction_type: str


class ReceiptData(BaseModel):
    """All values used to compose one receipt and its metadata.

    Attributes:
        store: Merchant name.
        date: Printed date.
        receipt_id: Transaction or receipt number.
        branch: Store or branch number.
        checkout: Register or checkout lane.
        phone: Merchant phone number.
        fax: Merchant fax number.
        address: Merchant address.
        email: Merchant email address.
        domain: Merchant web domain.
        items: Printed line items.
        subtotal: Sum of item and modifier totals before tax. Kiosk tickets
            price menu items tax-inclusive, so their subtotal is the grand total.
        vat_rate: Tax rate applied to the subtotal.
        vat: Tax amount. For kiosk tickets this is the portion included in
            ``subtotal`` and ``total``.
        total: Final amount due.
        barcode: Machine-readable receipt value.
        time: Printed time of day, in the format used by the preset.
        payment_method: Tender printed on the receipt, such as ``VISA``.
        order_number: Customer-facing pickup number on fast-food receipts.
        restaurant: Table-service details for restaurant checks.
        produce: Market hours and cash checkout details for produce receipts.
        kiosk: Queue, kiosk, and card-terminal details for kiosk tickets.
    """

    model_config = ConfigDict(frozen=True)

    store: str
    date: str
    receipt_id: str
    branch: str
    checkout: str
    phone: str
    fax: str
    address: str
    email: str
    domain: str
    items: tuple[LineItem, ...]
    subtotal: float
    vat_rate: float
    vat: float
    total: float
    barcode: str
    time: str | None = None
    payment_method: str | None = None
    order_number: str | None = None
    restaurant: RestaurantCheck | None = None
    produce: ProduceCheckout | None = None
    kiosk: KioskCheck | None = None

    @model_serializer(mode="wrap")
    def _serialize(self, handler: SerializerFunctionWrapHandler):  # noqa: ANN202
        """Omit preset-specific fields from layouts that never use them."""
        data = handler(self)
        if self.order_number is None:
            data.pop("order_number", None)
        if self.restaurant is None:
            data.pop("restaurant", None)
        if self.produce is None:
            data.pop("produce", None)
        if self.kiosk is None:
            data.pop("kiosk", None)
        return data

    def as_dict(self) -> dict[str, object]:
        """Return a JSON-ready mapping, with tuples converted to lists."""
        return self.model_dump(mode="json")


@dataclass(frozen=True, slots=True)
class GeneratedReceipt:
    """A rendered receipt, its metadata, layout, and generating seed."""

    image: Image.Image
    data: ReceiptData
    seed: int
    layout: Layout
    noisy: bool = False
    rotated: bool = False
    photo: bool = False

    def save(self, path: str | Path, *, format: str | None = None) -> Path:
        """Write the image and return the created path.

        Args:
            path: Destination file. Parent directories are created.
            format: Pillow format name. Inferred from the suffix by default.
        """
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)

        chosen = (format or target.suffix.lstrip(".") or "png").upper()
        chosen = "JPEG" if chosen == "JPG" else chosen
        image = self.image.convert("RGB") if chosen in _RGB_FORMATS else self.image
        image.save(target, format=chosen)
        return target

    def save_metadata(self, path: str | Path) -> Path:
        """Write a JSON sidecar next to ``path`` and return its location.

        The sidecar has the same stem as the image and a ``.json`` suffix.
        """
        image_path = Path(path)
        target = image_path.with_suffix(".json")
        target.parent.mkdir(parents=True, exist_ok=True)

        payload: dict[str, object] = {
            "seed": self.seed,
            "noisy": self.noisy,
            "rotated": self.rotated,
            "photo": self.photo,
            "image": image_path.name,
            "layout": self.layout.model_dump(mode="json"),
            **self.data.as_dict(),
        }
        target.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        return target
