"""Domain models for generated receipt data and rendered files."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from PIL import Image
from pydantic import BaseModel, ConfigDict, Field

from .layout import Layout

_RGB_FORMATS = frozenset({"JPEG", "PDF"})


class LineItem(BaseModel):
    """One product row and the values used to calculate its total.

    Attributes:
        code: Product barcode/identifier.
        name: Product name as printed.
        quantity: Number of units, or kilograms for weighed goods.
        unit_price: Price per unit, or price per kilogram for weighed goods.
        total: Row total, equal to ``quantity * unit_price`` rounded to agorot.
        weighed: Whether the row is priced by weight.
        weighed_price: Price per kilogram shown on weighed rows; ``None`` for
            unit-priced rows.
    """

    model_config = ConfigDict(frozen=True)

    code: str
    name: str
    quantity: float = Field(gt=0)
    unit_price: float = Field(ge=0)
    total: float = Field(ge=0)
    weighed: bool = True
    weighed_price: float | None = Field(default=None, ge=0)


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
        subtotal: Sum of line totals before tax.
        vat_rate: Tax rate applied to the subtotal.
        vat: Tax amount.
        total: Final amount due.
        barcode: Machine-readable receipt value.
        time: Printed time of day, ``HH:MM``.
        payment_method: Tender printed on the receipt, such as ``VISA``.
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
