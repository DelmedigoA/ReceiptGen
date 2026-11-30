"""Plain data types describing a generated receipt.

Keeping the data separate from rendering has two benefits: callers can ask for
metadata without decoding an image, and the generator can be tested without
pixel comparisons.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class LineItem:
    """A single product row on a receipt.

    ``quantity`` is kilograms for weighed goods and a whole count for unit
    items. ``unit_price`` is the price per kilogram or per unit, while
    ``total`` is what the row adds to the subtotal.
    """

    code: str
    name: str
    quantity: float
    unit_price: float
    total: float
    weighed: bool

    @property
    def unit(self) -> str:
        """Hebrew unit label appropriate for this row."""
        return "ק״ג" if self.weighed else "יח׳"

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-friendly representation with money rounded to agorot."""
        return {
            "code": self.code,
            "name": self.name,
            "quantity": round(self.quantity, 3),
            "unit": self.unit,
            "unit_price": round(self.unit_price, 2),
            "total": round(self.total, 2),
            "weighed": self.weighed,
        }


@dataclass(frozen=True, slots=True)
class ReceiptData:
    """Everything printed on, or encoded into, one receipt."""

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
    payment_method: str
    card_last4: str | None
    currency: str

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-friendly representation suitable for dataset labels."""
        return {
            "store": self.store,
            "date": self.date,
            "receipt_id": self.receipt_id,
            "branch": self.branch,
            "checkout": self.checkout,
            "phone": self.phone,
            "fax": self.fax,
            "address": self.address,
            "email": self.email,
            "domain": self.domain,
            "items": [item.as_dict() for item in self.items],
            "subtotal": round(self.subtotal, 2),
            "vat_rate": self.vat_rate,
            "vat": round(self.vat, 2),
            "total": round(self.total, 2),
            "currency": self.currency,
            "payment_method": self.payment_method,
            "card_last4": self.card_last4,
            "barcode": self.barcode,
        }
