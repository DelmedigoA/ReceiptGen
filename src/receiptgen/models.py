"""Domain models for generated receipt data and rendered files."""

from __future__ import annotations

import json
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Literal

from PIL import Image
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SerializerFunctionWrapHandler,
    model_serializer,
    model_validator,
)

from .config import ReceiptConfig
from .layout import Layout
from .layouts.cafe_note import CafeNoteDetails
from .layouts.closed_bill import ClosedBillDetails
from .layouts.grocery_vat import GroceryVatDetails
from .layouts.tea_bar import TeaBarDetails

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
        weight_unit: Explicit weight unit recorded by weight-aware presets.
        tax_class: Warehouse tax flag printed beside the item.
        rx_number: Prescription identifier printed on a pharmacy slip.
        days_supply: Prescription quantity measured in days.
        refills: Number of refills authorized for the prescription.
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
    weight_unit: Literal["lb", "kg"] | None = None
    tax_class: Literal["A", "E"] | None = None
    rx_number: str | None = None
    days_supply: int | None = Field(default=None, ge=1)
    refills: int | None = Field(default=None, ge=0)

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
        if self.tax_class is None:
            data.pop("tax_class", None)
        if self.rx_number is None:
            data.pop("rx_number", None)
        if self.days_supply is None:
            data.pop("days_supply", None)
        if self.refills is None:
            data.pop("refills", None)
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


class SettledTicketDetails(BaseModel):
    """Order, ticket, and cash details printed on a settled restaurant ticket."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    server: str
    station: int = Field(ge=1)
    order_number: str
    customer_name: str
    guests: int = Field(ge=1)
    ticket_number: int = Field(ge=1)
    created_at: str
    settled_at: str
    cash_tendered: float = Field(ge=0)
    change: float = Field(ge=0)


class SplitSeat(BaseModel):
    """One numbered seat and the amounts of its consecutive items."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    number: int = Field(ge=1)
    item_count: int = Field(ge=1)
    subtotal: float = Field(ge=0)
    tax: float = Field(ge=0)
    total: float = Field(ge=0)


class SplitSeatDetails(BaseModel):
    """Dining-room fields and seat totals for an unpaid check in USD."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    currency: Literal["USD"] = "USD"
    server: str
    table: str
    seats: tuple[SplitSeat, ...] = Field(min_length=1)
    suggested_gratuity: tuple[GratuitySuggestion, ...]


class ComalitoCheck(BaseModel):
    """Dine-in order fields printed by the Comalito layout."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    table: str
    guests: int = Field(ge=1)
    service_charge: float = Field(ge=0)
    uen: str


class TableServiceCheck(BaseModel):
    """Dining-room and discount details for a paid restaurant receipt."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    server: str
    table: str
    order_number: int = Field(ge=1)
    guests: int = Field(ge=1)
    invoice: str
    discount_rate: int = Field(ge=1, le=100)
    discount: float = Field(ge=0)
    saved: float = Field(ge=0)
    vat_included: bool = False


class PaidRestaurantCheck(BaseModel):
    """Card settlement fields for a paid table-service check."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    server: str
    table: str
    card_brand: str
    card_last_four: str = Field(pattern=r"^\d{4}$")
    tip_rate: int = Field(gt=0, le=100)
    tip: float = Field(ge=0)
    final_total: float = Field(ge=0)


class ProduceCheckout(BaseModel):
    """The market hours and cash reconciliation printed on a produce receipt."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    profile_id: str
    hours: str
    item_count: int = Field(ge=1)
    cashier: str | None = None
    cash_tendered: float = Field(ge=0)
    change: float = Field(ge=0)


class RetailCheckout(BaseModel):
    """Synthetic operator and card details printed on a retail receipt."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    operator: str
    card_last_four: str
    approval: str


class WarehouseTaxLine(BaseModel):
    """One printed warehouse tax class with its rate and collected amount."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    code: Literal["A", "E"]
    rate: float = Field(ge=0)
    amount: float = Field(ge=0)


class WarehouseCheckout(BaseModel):
    """Membership, tax, and register details for a warehouse receipt."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    profile_id: str
    member_number: str
    member_line_total: float = Field(ge=0)
    item_count: int = Field(ge=0)
    tax_lines: tuple[WarehouseTaxLine, ...]
    check_member_printed: float = Field(ge=0)
    change: float = Field(ge=0)
    operator: str
    operator_id: str
    terminal: str
    transaction: str


class FuelCheckout(BaseModel):
    """Pump, card authorization, and loyalty details for a fuel receipt."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    store_number: str
    city: str
    region: str
    postal: str
    pump: str
    grade: str
    gallons: float = Field(gt=0)
    price_per_gallon: float = Field(gt=0)
    card_last_four: str
    terminal: str
    approval: str
    trans_type: str
    entry_method: str
    points_earned: int = Field(ge=0)
    points_balance: int = Field(ge=0)


class PharmacyCheckout(BaseModel):
    """Patient, prescriber, and insurance fields for a pharmacy receipt."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    patient: str
    prescriber: str
    plan: str
    insurance_paid: float = Field(ge=0)
    rx_count: int = Field(ge=1)
    pharmacist: str
    card_last_four: str
    approval: str


class CanteenCheckout(BaseModel):
    """Card tender and UK VAT display fields for a paid canteen receipt."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    currency: Literal["GBP"] = "GBP"
    prices_include_vat: Literal[True] = True
    wordmark: str
    vat_reference: str
    card_last_four: str = Field(pattern=r"^[0-9]{4}$")
    cashless_tendered: float = Field(ge=0)
    cashier: str


class BigBoxCheckout(BaseModel):
    """Cash settlement and synthetic gift-card activation fields."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    currency: Literal["USD"] = "USD"
    lane_operator: str
    cash_tendered: float = Field(ge=0)
    change: float = Field(ge=0)
    account_last_four: str = Field(pattern=r"^[0-9]{4}$")
    approval_code: str
    activation_reference: str
    beginning_balance: float = Field(default=0, ge=0)
    activation_amount: float = Field(gt=0)
    ending_balance: float = Field(gt=0)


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
        subtotal: Net amount before tax. UK canteen item prices include VAT.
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
        settled_ticket: Server, order, ticket, and payment details for a settled ticket.
        split_seat: Seat breakdown and gratuity suggestions for a restaurant check.
        grocery_vat: Item pack sizes, tax classes, and VAT invoice details.
        cafe_note: French café transaction and included VAT details.
        closed_bill: Cash tender, change, and closing details for a crêperie bill.
        table_service: Table, invoice, discount, and savings for discounted checks.
        tea_bar: Queue, POS metadata, discount, and footer for tea-bar tickets.
        paid_restaurant: Selected tip and card settlement for paid checks.
        produce: Market hours and cash checkout details for produce receipts.
        retail: Operator and masked card details for general retail receipts.
        warehouse: Membership and per-class tax details for warehouse receipts.
        pharmacy: Patient, plan, and card details for pharmacy slips.
        fuel: Pump, card authorization, and loyalty details for fuel receipts.
        canteen: Currency, VAT convention, and card checkout for UK canteen receipts.
        big_box: Big-box cash settlement and gift-card activation details.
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
    cafe_order_time: str | None = None
    cafe_cashier: str | None = None
    cafe_waiter: str | None = None
    cafe_tax_cents: int | None = None
    cafe_rounding_cents: int | None = None
    cafe_tender_cents: int | None = None
    cafe_change_cents: int | None = None
    restaurant: RestaurantCheck | None = None
    settled_ticket: SettledTicketDetails | None = None
    split_seat: SplitSeatDetails | None = None
    grocery_vat: GroceryVatDetails | None = None
    cafe_note: CafeNoteDetails | None = None
    closed_bill: ClosedBillDetails | None = None
    comalito: ComalitoCheck | None = None
    tea_bar: TeaBarDetails | None = None
    service_charge: float | None = None
    table_service: TableServiceCheck | None = None
    paid_restaurant: PaidRestaurantCheck | None = None
    canteen: CanteenCheckout | None = None
    produce: ProduceCheckout | None = None
    retail: RetailCheckout | None = None
    warehouse: WarehouseCheckout | None = None
    pharmacy: PharmacyCheckout | None = None
    fuel: FuelCheckout | None = None

    @model_validator(mode="after")
    def _validate_fuel_totals(self) -> ReceiptData:
        """Keep the dispensed volume and posted price equal to the printed subtotal."""
        if self.fuel is None:
            return self
        cents = Decimal("0.01")
        expected = (
            Decimal(str(self.fuel.gallons)) * Decimal(str(self.fuel.price_per_gallon))
        ).quantize(cents, rounding=ROUND_HALF_UP)
        subtotal = Decimal(str(self.subtotal)).quantize(cents)
        tax = Decimal(str(self.vat)).quantize(cents)
        total = Decimal(str(self.total)).quantize(cents)
        if len(self.items) != 1 or expected != subtotal:
            raise ValueError("fuel volume times unit price must equal the printed subtotal")
        if total != subtotal + tax:
            raise ValueError("fuel total must equal the fuel subtotal plus tax")
        return self

    @model_validator(mode="after")
    def _validate_pharmacy_totals(self) -> ReceiptData:
        """Keep pharmacy item charges, insurance, and patient payment balanced."""
        if self.pharmacy is None:
            return self
        cents = Decimal("0.01")
        subtotal = sum((Decimal(str(item.total)) for item in self.items), Decimal(0))
        insurance = Decimal(str(self.pharmacy.insurance_paid)).quantize(cents)
        if self.pharmacy.rx_count != len(self.items):
            raise ValueError("pharmacy prescription count must match its item rows")
        if Decimal(str(self.subtotal)).quantize(cents) != subtotal:
            raise ValueError("pharmacy subtotal must equal the prescription charges")
        if Decimal(str(self.vat)).quantize(cents) != 0 or self.vat_rate != 0:
            raise ValueError("pharmacy receipts are tax exempt")
        if Decimal(str(self.total)).quantize(cents) != subtotal - insurance:
            raise ValueError("pharmacy patient payment must equal charges after insurance")
        return self

    @model_validator(mode="after")
    def _validate_settled_ticket_totals(self) -> ReceiptData:
        """Keep the printed item, tax, total, and cash values consistent."""
        if self.settled_ticket is None:
            return self
        cents = Decimal("0.01")
        subtotal = sum((Decimal(str(item.total)) for item in self.items), Decimal(0))
        tax = (subtotal * Decimal(str(self.vat_rate))).quantize(cents, rounding=ROUND_HALF_UP)
        total = subtotal + tax
        paid = Decimal(str(self.settled_ticket.cash_tendered))
        change = Decimal(str(self.settled_ticket.change))
        actual = tuple(
            Decimal(str(value)).quantize(cents) for value in (self.subtotal, self.vat, self.total)
        )
        if actual != (subtotal, tax, total):
            raise ValueError("settled-ticket subtotal, tax, and total must reconcile")
        if (paid - change).quantize(cents) != total:
            raise ValueError("settled-ticket cash tender and change must reconcile with total")
        return self

    @model_validator(mode="after")
    def _validate_closed_bill_totals(self) -> ReceiptData:
        """Require whole-rupiah amounts and a balanced cash transaction."""
        if self.closed_bill is None:
            return self
        rows = tuple(Decimal(str(item.total)) for item in self.items)
        subtotal = Decimal(str(self.subtotal))
        total = Decimal(str(self.total))
        tendered = Decimal(str(self.closed_bill.cash_tendered))
        change = Decimal(str(self.closed_bill.change))
        if any(amount != amount.to_integral_value() for amount in (*rows, tendered, change)):
            raise ValueError("closed-bill amounts must be whole rupiah")
        if subtotal != sum(rows) or total != subtotal or self.vat != 0 or self.vat_rate != 0:
            raise ValueError("closed-bill item charges must match the tax-free total")
        if tendered - change != total:
            raise ValueError("closed-bill cash tender and change must reconcile with total")
        return self

    @model_validator(mode="after")
    def _validate_tea_bar_totals(self) -> ReceiptData:
        """Keep the discount, GST, and grand total consistent with the printed rows."""
        if self.tea_bar is None:
            return self
        cents = Decimal("0.01")
        subtotal = sum((Decimal(str(item.total)) for item in self.items), Decimal(0))
        discount = (subtotal * self.tea_bar.discount_rate / 100).quantize(
            cents, rounding=ROUND_HALF_UP
        )
        taxable = subtotal - discount
        tax = (taxable * Decimal(str(self.vat_rate))).quantize(cents, rounding=ROUND_HALF_UP)
        total = taxable + tax
        actual = tuple(
            Decimal(str(value))
            for value in (
                self.subtotal,
                self.tea_bar.discount,
                self.tea_bar.subtotal_after_discount,
                self.vat,
                self.total,
            )
        )
        if actual != (subtotal, discount, taxable, tax, total):
            raise ValueError("tea-bar subtotal, discount, tax, and total must reconcile")
        return self

    @model_validator(mode="after")
    def _validate_table_service_totals(self) -> ReceiptData:
        """Keep a discounted dining total consistent with its printed rows."""
        if self.table_service is None:
            return self
        cents = Decimal("0.01")
        subtotal = sum((Decimal(str(item.total)) for item in self.items), Decimal(0))
        discount = (subtotal * self.table_service.discount_rate / 100).quantize(
            cents, rounding=ROUND_HALF_UP
        )
        taxable = subtotal - discount
        if self.table_service.vat_included:
            total = taxable
            tax = (
                total * Decimal(str(self.vat_rate)) / (1 + Decimal(str(self.vat_rate)))
            ).quantize(cents, rounding=ROUND_HALF_UP)
        else:
            tax = (taxable * Decimal(str(self.vat_rate))).quantize(cents, rounding=ROUND_HALF_UP)
            total = taxable + tax
        actual = tuple(
            Decimal(str(value))
            for value in (
                self.subtotal,
                self.table_service.discount,
                self.table_service.saved,
                self.vat,
                self.total,
            )
        )
        if actual != (subtotal, discount, discount, tax, total):
            raise ValueError("table-service subtotal, discount, tax, and total must reconcile")
        return self

    @model_validator(mode="after")
    def _validate_paid_restaurant(self) -> ReceiptData:
        """Reconcile a paid check's tip and authorized total to printed values."""
        if self.paid_restaurant is None:
            return self
        cents = Decimal("0.01")
        printed_tip = Decimal(str(self.paid_restaurant.tip))
        printed_final = Decimal(str(self.paid_restaurant.final_total))
        if printed_tip.quantize(cents, rounding=ROUND_HALF_UP) != printed_tip:
            raise ValueError("paid restaurant tip must be recorded to cents")
        if printed_final.quantize(cents, rounding=ROUND_HALF_UP) != printed_final:
            raise ValueError("paid restaurant final_total must be recorded to cents")
        expected_tip = (Decimal(str(self.subtotal)) * self.paid_restaurant.tip_rate / 100).quantize(
            cents, rounding=ROUND_HALF_UP
        )
        if printed_tip != expected_tip:
            raise ValueError("paid restaurant tip must match the selected rate and subtotal")
        expected_final = Decimal(str(self.total)) + expected_tip
        if printed_final != expected_final:
            raise ValueError("paid restaurant final_total must include the tip")
        return self

    big_box: BigBoxCheckout | None = None
    kiosk: KioskCheck | None = None

    @model_serializer(mode="wrap")
    def _serialize(self, handler: SerializerFunctionWrapHandler):  # noqa: ANN202
        """Omit preset-specific fields from layouts that never use them."""
        data = handler(self)
        if self.order_number is None:
            data.pop("order_number", None)
        if self.restaurant is None:
            data.pop("restaurant", None)
        if self.settled_ticket is None:
            data.pop("settled_ticket", None)
        for key in ("split_seat", "grocery_vat", "cafe_note", "closed_bill"):
            if data.get(key) is None:
                data.pop(key, None)
        if self.comalito is None:
            data.pop("comalito", None)
        if self.tea_bar is None:
            data.pop("tea_bar", None)
        if self.service_charge is None:
            data.pop("service_charge", None)
        if self.table_service is None:
            data.pop("table_service", None)
        if self.paid_restaurant is None:
            data.pop("paid_restaurant", None)
        if self.canteen is None:
            data.pop("canteen", None)
        if self.produce is None:
            data.pop("produce", None)
        if self.cafe_order_time is None:
            for key in (
                "cafe_order_time",
                "cafe_cashier",
                "cafe_waiter",
                "cafe_tax_cents",
                "cafe_rounding_cents",
                "cafe_tender_cents",
                "cafe_change_cents",
            ):
                data.pop(key, None)
        if self.retail is None:
            data.pop("retail", None)
        if self.warehouse is None:
            data.pop("warehouse", None)
        if self.pharmacy is None:
            data.pop("pharmacy", None)
        if self.fuel is None:
            data.pop("fuel", None)
        if self.big_box is None:
            data.pop("big_box", None)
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
    wrinkles: bool = True
    background: bool = False
    settings: ReceiptConfig | None = None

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
            "wrinkles": self.wrinkles,
            "background": self.background,
            "image": image_path.name,
            "layout": self.layout.model_dump(mode="json"),
            **self.data.as_dict(),
        }
        if self.settings is not None:
            payload["settings"] = self.settings.model_dump(mode="json", exclude_unset=True)
        target.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        return target
