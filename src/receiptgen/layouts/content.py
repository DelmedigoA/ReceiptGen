"""Build receipt content independently of drawing.

Keeping content generation separate lets layouts reorder sections without
depending on which section ran first. Totals are always derived from the same
items that are printed.
"""

from __future__ import annotations

import random
from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from faker import Faker

from ..config import ReceiptConfig
from ..data.catalog import Catalog
from ..data.identifiers import (
    random_barcode,
    random_branch,
    random_checkout,
    random_payment_method,
    random_product_code,
    random_receipt_id,
    random_time,
    random_us_date,
    random_us_phone,
)
from ..layout import LayoutPreset
from ..models import (
    ComalitoCheck,
    FuelCheckout,
    GratuitySuggestion,
    ItemModifier,
    KioskCheck,
    LineItem,
    PaidRestaurantCheck,
    PharmacyCheckout,
    ReceiptData,
    RestaurantCheck,
    RetailCheckout,
    SettledTicketDetails,
    TableServiceCheck,
    WarehouseCheckout,
    WarehouseTaxLine,
)
from . import cafe_note, closed_bill, grocery_vat, split_seat, tea_bar
from .big_box import build_big_box_data
from .canteen import build_canteen_data

_RECEIPT_BUILDERS = {
    LayoutPreset.SPLIT_SEAT: split_seat.build_data,
    LayoutPreset.GROCERY_VAT: grocery_vat.build_data,
    LayoutPreset.CAFE_NOTE: cafe_note.build_data,
    LayoutPreset.CLOSED_BILL: closed_bill.build_data,
    LayoutPreset.TEA_BAR: tea_bar.build_data,
}

_WAREHOUSE_BRAND_STARTS = (
    "ALDER",
    "AMBER",
    "BIRCH",
    "CEDAR",
    "CLOVER",
    "COPPER",
    "FERN",
    "FLINT",
    "MAPLE",
    "WILLOW",
)
_WAREHOUSE_BRAND_ENDS = (
    "ARC",
    "BEND",
    "BRIDGE",
    "CREST",
    "FIELD",
    "GATE",
    "LINE",
    "RIDGE",
    "VALE",
    "YARD",
)
_WAREHOUSE_BRANCHES = (
    ("Alder Crossing", "16375 N. Meridian St.", "CO 80023"),
    ("West Finch", "908 Harbor Rd.", "TX 78703"),
    ("Cedar Vale", "2400 Foundry Ave.", "TX 78702"),
)
_WAREHOUSE_GENERAL_MERCHANDISE = (
    "FOIL SHEET 200",
    "PAPER TOWEL 12",
    "DISH SOAP 2PK",
    "TRASH BAGS 80CT",
    "STORAGE BIN 4PK",
    "LED BULB 6PK",
)
_WAREHOUSE_ABBREVIATIONS = {
    "GROUND": "GRND",
    "CHICKEN": "CHKN",
    "CHEDDAR": "CHED",
    "MOZZARELLA": "MOZZ",
    "PARMESAN": "PARM",
    "ORGANIC": "ORG",
    "TOMATOES": "TOMATO",
    "POTATOES": "POTATO",
    "STRAWBERRIES": "STRAWBERRY",
    "BLUEBERRIES": "BLUEBERRY",
    "RASPBERRIES": "RASPBERRY",
    "AVOCADOS": "AVOCADO",
    "BREAKFAST": "BRKFST",
    "SAUSAGE": "SASG",
    "VEGETABLE": "VEG",
    "PEANUT": "PNUT",
    "BUTTER": "BTR",
    "YOGURT": "YOG",
    "CHEESE": "CHS",
}
_WAREHOUSE_OPERATORS = ("PEPPER", "MAPLE", "CEDAR", "JUNIPER", "SAGE", "CLOVER")
_WAREHOUSE_TAX_RATES = {"A": Decimal("0.0850"), "E": Decimal("0.0375")}

_PHARMACY_STORES = (
    ("ALDER DRUG", "412 Lantern Way", "Alder Crossing, CA 00000"),
    ("NORTHGATE PHARMACY", "88 Foundry Ave.", "Cedar Vale, CA 00000"),
    ("BLUEBIRD DRUGS", "1440 Clover Walk", "West Finch, CA 00000"),
    ("PARKSIDE PHARMACY", "27 Harbor Rd.", "West Finch, CA 00000"),
    ("CEDAR LANE DRUG", "905 Cedar Lane", "Alder Crossing, CA 00000"),
)
_PHARMACY_MEDICATIONS = (
    ("ATORVASTATIN", "20 MG", "TAB"),
    ("LISINOPRIL", "10 MG", "TAB"),
    ("METFORMIN", "500 MG", "TAB"),
    ("LEVOTHYROXINE", "50 MCG", "TAB"),
    ("AMLODIPINE", "5 MG", "TAB"),
    ("OMEPRAZOLE", "20 MG", "CAP"),
    ("SERTRALINE", "50 MG", "TAB"),
    ("MONTELUKAST", "10 MG", "TAB"),
    ("GABAPENTIN", "300 MG", "CAP"),
    ("HYDROCHLOROTHIAZIDE", "25 MG", "TAB"),
)
_PHARMACY_PATIENTS = (
    "MORGAN REED",
    "TAYLOR BENNETT",
    "JAMIE PARK",
    "ALEX RIVERA",
    "CASEY MORGAN",
    "DREW SULLIVAN",
)
_PHARMACY_PRESCRIBERS = (
    "DR. ELLIS WARREN",
    "DR. PRIYA SHAH",
    "DR. NOAH KIM",
    "DR. MAYA PATEL",
    "DR. LENA BROOKS",
)
_PHARMACY_PLANS = ("BLUE HORIZON PPO", "NORTHSTAR RX", "CIVIC HEALTH PLAN", "MERIDIAN CARE")
_PHARMACY_PHARMACISTS = ("AL, RPH", "MK, PHARMD", "JR, RPH", "TS, PHARMD")
_PHARMACY_CARD_METHODS = ("VISA", "MASTERCARD", "DEBIT")

_FUEL_BRANDS = ("OPENROAD", "NORTHGATE", "RIDGELINE", "HARBOR", "MESA STOP", "BLUE OAK")
_FUEL_CITIES = (
    ("Marion", "IA", "50613"),
    ("Clifton", "OH", "44121"),
    ("Ashford", "NC", "27203"),
    ("Bristol", "TN", "37620"),
    ("Cedar Falls", "IA", "50613"),
    ("Dover", "NH", "03820"),
)
_FUEL_GRADES = ("Regular", "Plus", "Premium", "Diesel")
_FUEL_TRANS_TYPES = ("CAPTURE", "SALE")
_FUEL_ENTRY_METHODS = ("ICR", "CHIP", "SWIPE")


def build_receipt_data(
    config: ReceiptConfig,
    catalog: Catalog | None,
    rng: random.Random,
    preset: LayoutPreset,
    *,
    seed: int | None = None,
) -> ReceiptData:
    """Generate every value needed to draw one receipt.

    The ``seed`` keyword keeps independently generated family details stable.
    """
    if builder := _RECEIPT_BUILDERS.get(preset):
        return builder(config, seed=seed if seed is not None else rng.getrandbits(32))
    if preset is LayoutPreset.CANTEEN_UK:
        return build_canteen_data(config, rng, seed=seed)
    if preset is LayoutPreset.BIG_BOX:
        return build_big_box_data(config, seed if seed is not None else rng.getrandbits(32))
    if preset in (
        LayoutPreset.BBQ,
        LayoutPreset.FUEL,
        LayoutPreset.PHARMACY,
        LayoutPreset.WAREHOUSE,
    ):
        seed = seed if seed is not None else rng.getrandbits(32)
        if preset is LayoutPreset.FUEL:
            return _fuel_data(config, seed=seed)
        if preset is LayoutPreset.PHARMACY:
            return _pharmacy_data(config, seed=seed)
        if catalog is None:
            raise ValueError(f"{preset.value} requires a product catalogue")
        if preset is LayoutPreset.BBQ:
            return _bbq_data(config, catalog, seed=seed)
        return _warehouse_data(config, catalog, seed=seed)
    if preset is LayoutPreset.PRODUCE or (config.semantic is not None and config.semantic.enabled):
        from ..data.semantics import build_semantic_data

        return build_semantic_data(
            config,
            catalog,
            seed if seed is not None else rng.getrandbits(32),
            preset,
        )
    if catalog is None:
        raise ValueError(f"{preset.value} requires a product and store catalogue")
    if preset is LayoutPreset.RETAIL:
        return _retail_data(config, catalog, rng, seed=seed)
    if preset is LayoutPreset.RESTAURANT:
        return _restaurant_data(config, catalog, rng)
    if preset is LayoutPreset.KIOSK:
        return _kiosk_data(config, catalog, rng)
    if preset is LayoutPreset.RESTAURANT_CHECK:
        return _paid_restaurant_data(config, catalog, rng, seed=seed)
    if preset is LayoutPreset.COMALITO:
        return _comalito_data(config, catalog, rng)
    if preset is LayoutPreset.TABLE_SERVICE:
        return _table_service_data(config, catalog, seed=seed, rng=rng)
    if preset is LayoutPreset.SETTLED_TICKET:
        return _settled_ticket_data(config, catalog, seed=seed, rng=rng)
    if preset is LayoutPreset.CAFE:
        return _cafe_data(config, catalog, rng)

    fake = Faker(config.faker_locale)
    fake.seed_instance(rng.getrandbits(32))

    store = catalog.random_store(rng)
    phone = random_us_phone(rng)
    fax = random_us_phone(rng)
    address = fake.address().replace("(", "").replace(")", "")
    email = fake.ascii_company_email()
    domain = fake.domain_name()
    receipt_id = random_receipt_id(rng)
    branch = random_branch(rng)
    checkout = random_checkout(rng)
    date = random_us_date(rng)
    time: str | None = random_time(rng)
    payment_method: str | None = random_payment_method(rng)

    items = _build_items(config, catalog, rng, preset)
    modifier_total = sum(mod.total or 0 for item in items for mod in item.modifiers)
    subtotal = round(sum(item.total for item in items) + modifier_total, 2)
    vat = round(subtotal * config.vat_rate, 2)
    total = round(subtotal + vat, 2)
    barcode = random_barcode(rng)
    order_number = None
    if preset is LayoutPreset.FAST_FOOD:
        order_number = str(rng.randint(100, 999))
        hours, minutes = (time or "12:00").split(":")
        hour = int(hours)
        time = (
            f"{hour % 12 or 12:02d}:{minutes}:{rng.randrange(60):02d} {'AM' if hour < 12 else 'PM'}"
        )

    return ReceiptData(
        store=store,
        date=date,
        receipt_id=receipt_id,
        branch=branch,
        checkout=checkout,
        phone=phone,
        fax=fax,
        address=address,
        email=email,
        domain=domain,
        items=items,
        subtotal=subtotal,
        vat_rate=config.vat_rate,
        vat=vat,
        total=total,
        barcode=barcode,
        time=time,
        payment_method=payment_method,
        order_number=order_number,
    )


def _restaurant_data(config: ReceiptConfig, catalog: Catalog, rng: random.Random) -> ReceiptData:
    """Build an unpaid restaurant check using a fictional business identity."""
    store = catalog.random_store(rng)
    city = rng.choice(("Alder Crossing", "Cedar Vale", "West Finch"))
    street = rng.choice(("Lantern Way", "Clover Walk", "Fable Lane"))
    address = f"{rng.randint(20, 980)} {street}\n{city}, CA 00000"
    phone = f"213 555 {rng.randint(100, 199):04d}"
    domain = "www." + "".join(char.lower() for char in store if char.isascii() and char.isalnum())
    domain = domain + ".example" if domain != "www." else "www.dining.example"
    month, day, year = map(int, random_us_date(rng).split("/"))
    hour, minute = map(int, random_time(rng).split(":"))
    table = rng.choice(("", "", "Bar ", "Patio "))
    item_count = rng.randint(config.min_items, config.max_items)
    items = tuple(
        LineItem(
            code=random_product_code(rng),
            name=name,
            quantity=1,
            unit_price=cents / 100,
            total=cents / 100,
            weighed=False,
        )
        for name in catalog.sample_products(rng, item_count)
        for cents in (rng.randrange(650, 2651, 50),)
    )
    subtotal = sum(Decimal(str(item.total)) for item in items)
    tax = (subtotal * Decimal(str(config.vat_rate))).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    total = subtotal + tax
    suggestions = []
    for rate in (18, 20, 22):
        tip = (subtotal * rate / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        suggestions.append(GratuitySuggestion(rate=rate, tip=float(tip), total=float(total + tip)))
    return ReceiptData(
        store=store,
        date=f"{month}/{day}/{year % 100:02d}",
        time=f"{hour % 12 or 12}:{minute:02d} {'AM' if hour < 12 else 'PM'}",
        address=address,
        phone=phone,
        fax=phone,
        domain=domain,
        email=f"hello@{domain.removeprefix('www.')}",
        receipt_id=str(rng.randint(100_000, 999_999)),
        branch="1",
        checkout="1",
        items=items,
        subtotal=float(subtotal),
        vat_rate=config.vat_rate,
        vat=float(tax),
        total=float(total),
        barcode=random_barcode(rng),
        restaurant=RestaurantCheck(
            server=rng.choice(("Ellis M", "Iris K", "Jules T", "Mara V", "Rowan P")),
            table=f"{table}{rng.randint(1, 24)}",
            suggested_gratuity=tuple(suggestions),
        ),
    )


def _settled_ticket_data(
    config: ReceiptConfig, catalog: Catalog, *, seed: int | None, rng: random.Random
) -> ReceiptData:
    """Build a fictional, cash-settled phone order with replayable components."""
    if seed is None:
        seed = rng.getrandbits(32)
    identity_rng = random.Random(f"{seed}:settled-ticket:identity")
    basket_rng = random.Random(f"{seed}:settled-ticket:basket")
    transaction_rng = random.Random(f"{seed}:settled-ticket:transaction")
    clock_rng = random.Random(f"{seed}:settled-ticket:clock")
    store = catalog.random_store(identity_rng).upper()
    address = f"{identity_rng.randint(100, 899)} Orchard Street\nNew York, NY 10012"
    phone = f"(646) 555-{identity_rng.randrange(1000, 10000):04d}"
    servers = ("Alex", "Mara", "Jules", "Rowan", "Iris")
    customer_names = ("RILEY", "JORDAN", "CASEY", "TAYLOR", "MORGAN")

    count = basket_rng.randint(config.min_items, config.max_items)
    items_list: list[LineItem] = []
    for name in catalog.sample_products(basket_rng, count):
        cents = basket_rng.randrange(249, 3201, 5)
        items_list.append(
            LineItem(
                code=random_product_code(basket_rng),
                name=name.title(),
                quantity=1,
                unit_price=cents / 100,
                total=cents / 100,
                weighed=False,
            )
        )
    items = tuple(items_list)
    subtotal = sum((Decimal(str(item.total)) for item in items), Decimal(0))
    tax = (subtotal * Decimal(str(config.vat_rate))).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    total = subtotal + tax

    start = datetime(
        clock_rng.randint(2017, 2025),
        clock_rng.randint(1, 12),
        clock_rng.randint(1, 28),
        clock_rng.randint(10, 20),
        clock_rng.randrange(60),
        clock_rng.randrange(60),
    )
    settled = start + timedelta(minutes=clock_rng.randint(8, 34), seconds=clock_rng.randrange(60))
    created_at = start.strftime("%m/%d/%Y %I:%M:%S %p")
    settled_at = settled.strftime("%m/%d/%Y %I:%M:%S %p")
    printed_date = settled.strftime("%m/%d/%Y")
    time = settled.strftime("%I:%M:%S %p")

    paid_cents = (int(total * 100) // 500 + 1) * 500
    paid = Decimal(paid_cents) / 100
    change = paid - total
    order_number = str(transaction_rng.randint(100_000, 999_999))
    ticket_number = transaction_rng.randint(1, 99)
    station = transaction_rng.randint(1, 4)
    store_domain = "".join(char.lower() for char in store if char.isascii() and char.isalnum())
    domain = f"{store_domain or 'dining'}.example"

    return ReceiptData(
        store=store,
        date=printed_date,
        time=time,
        receipt_id=order_number,
        branch=str(station),
        checkout=str(station),
        phone=phone,
        fax=phone,
        address=address,
        email=f"hello@{domain}",
        domain=domain,
        items=items,
        subtotal=float(subtotal),
        vat_rate=config.vat_rate,
        vat=float(tax),
        total=float(total),
        barcode=random_barcode(transaction_rng),
        settled_ticket=SettledTicketDetails(
            server=transaction_rng.choice(servers),
            station=station,
            order_number=order_number,
            customer_name=transaction_rng.choice(customer_names),
            guests=transaction_rng.randint(1, 4),
            ticket_number=ticket_number,
            created_at=created_at,
            settled_at=settled_at,
            cash_tendered=float(paid),
            change=float(change),
        ),
    )


def _cafe_data(config: ReceiptConfig, catalog: Catalog, rng: random.Random) -> ReceiptData:
    """Build a dense café transaction with cent-exact GST and cash rounding."""
    products = catalog.sample_products(rng, rng.randint(config.min_items, config.max_items))
    store = catalog.random_store(rng)
    items = tuple(
        LineItem(
            code=random_product_code(rng),
            name=name,
            quantity=quantity,
            unit_price=rate / 100,
            total=quantity * rate / 100,
            weighed=False,
        )
        for name in products
        for quantity, rate in ((rng.choice((1, 1, 1, 2, 3, 4)), rng.randrange(130, 1651, 10)),)
    )
    subtotal_cents = sum(round(item.total * 100) for item in items)
    tax_cents = (subtotal_cents * 9 + 50) // 100
    rounding_cents = (5 - (subtotal_cents + tax_cents) % 5) % 5
    if rounding_cents > 2:
        rounding_cents -= 5
    total_cents = subtotal_cents + tax_cents + rounding_cents
    date = random_us_date(rng)
    hour, minute = map(int, random_time(rng).split(":"))
    stamp = f"{hour % 12 or 12:02d}:{minute:02d} {'AM' if hour < 12 else 'PM'}"
    street = rng.choice(("Lantern Road", "Clover Walk", "Fable Lane"))
    city = "Singapore 000000"
    address = f"{rng.randint(12, 980)} {street}\n{city}"
    return ReceiptData(
        store=store,
        date=date,
        receipt_id=f"{rng.choice(('JUN', 'SGC', 'CVT'))}{rng.randint(100000, 999999)}",
        branch="1",
        checkout=str(rng.randint(1, 8)),
        phone=f"+65 6{rng.randint(100, 999)} {rng.randint(1000, 9999)}",
        fax="",
        address=address,
        email="",
        domain="",
        items=items,
        subtotal=subtotal_cents / 100,
        vat_rate=0.09,
        vat=tax_cents / 100,
        total=total_cents / 100,
        barcode=random_barcode(rng),
        time=stamp,
        payment_method=rng.choice(("NETS", "VISA", "MASTERCARD")),
        cafe_order_time=stamp,
        cafe_cashier=rng.choice(("MIRA", "ELI", "JULES", "NOOR")),
        cafe_waiter=rng.choice(("SIVA", "ELI", "MARA", "ROWAN")),
        cafe_tax_cents=tax_cents,
        cafe_rounding_cents=rounding_cents,
        cafe_tender_cents=total_cents,
        cafe_change_cents=0,
    )


def _comalito_data(config: ReceiptConfig, catalog: Catalog, rng: random.Random) -> ReceiptData:
    """Build a fictional dine-in order with reconciled service charge and GST."""
    del catalog
    names = ("Adobo Quesadilla", "Asada Quesadilla", "Mushroom Quesadilla")
    count = rng.randint(config.min_items, config.max_items)
    selected = rng.sample(names, k=min(count, len(names)))
    items = tuple(
        LineItem(
            code=random_product_code(rng),
            name=name,
            quantity=1,
            unit_price=(price := rng.randrange(1200, 2201, 100)) / 100,
            total=price / 100,
            weighed=False,
        )
        for name in selected
    )
    subtotal = sum(Decimal(str(item.total)) for item in items)
    service = (subtotal * Decimal("0.10")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    tax = ((subtotal + service) * Decimal("0.09")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    total = subtotal + service + tax
    month, day, year = map(int, random_us_date(rng).split("/"))
    hour, minute = map(int, random_time(rng).split(":"))
    month_names = (
        "Jan",
        "Feb",
        "Mar",
        "Apr",
        "May",
        "Jun",
        "Jul",
        "Aug",
        "Sep",
        "Oct",
        "Nov",
        "Dec",
    )
    month_name = month_names[month - 1]
    return ReceiptData(
        store="Comalito",
        date=f"{day:02d} {month_name} {year}",
        time=f"{hour % 12 or 12}:{minute:02d}:{rng.randrange(60):02d}{'AM' if hour < 12 else 'PM'}",
        address="42 Ember Lane, Singapore",
        phone="+65 6000 6241",
        fax="+65 6000 6241",
        domain="comalito.example",
        email="hello@comalito.example",
        receipt_id=str(rng.randint(10000, 99999)),
        branch="1",
        checkout="LQ_POS2",
        items=items,
        subtotal=float(subtotal),
        vat_rate=0.09,
        vat=float(tax),
        total=float(total),
        barcode=random_barcode(rng),
        comalito=ComalitoCheck(
            table=f"T{rng.randint(1, 12)}",
            guests=rng.randint(1, 4),
            service_charge=float(service),
            uen="DEMO-6241",
        ),
        service_charge=float(service),
    )


def _table_service_data(
    config: ReceiptConfig, catalog: Catalog, *, seed: int | None, rng: random.Random
) -> ReceiptData:
    """Build a fictional discounted dining transaction from seed-derived streams."""
    if seed is None:
        seed = rng.getrandbits(32)
    identity_rng = random.Random(f"{seed}:table-service:identity")
    basket_rng = random.Random(f"{seed}:table-service:basket")
    transaction_rng = random.Random(f"{seed}:table-service:transaction")
    date_rng = random.Random(f"{seed}:table-service:date")
    store = identity_rng.choice(
        ("SAFFRON TABLE", "JUNIPER & MINT", "CLOVE HOUSE", "KITCHEN 29", "THE FIG ROOM")
    )
    street_number = identity_rng.randint(100, 899)
    address = f"{street_number} Orchard Street\nNew York, NY 10012"
    phone = f"(646) 555-{identity_rng.randrange(1000, 10000):04d}"
    month = date_rng.randint(1, 12)
    day = date_rng.randint(1, 28)
    year = date_rng.randint(2025, 2026)
    date = f"{month}/{day}/{year % 100:02d}"

    count = basket_rng.randint(config.min_items, config.max_items)
    items_list: list[LineItem] = []
    for name in catalog.sample_products(basket_rng, count):
        cents = basket_rng.randrange(395, 3001, 5)
        items_list.append(
            LineItem(
                code=random_product_code(basket_rng),
                name=name,
                quantity=1,
                unit_price=cents / 100,
                total=cents / 100,
                weighed=False,
            )
        )
    items = tuple(items_list)
    subtotal = sum((Decimal(str(item.total)) for item in items), Decimal(0))
    discount_rate = 50
    discount = (subtotal * discount_rate / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    taxable = subtotal - discount
    tax = (taxable * Decimal(str(config.vat_rate))).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    total = taxable + tax
    invoice = str(transaction_rng.randint(1000, 9999))
    base_time = random_time(transaction_rng)
    hour, minute = map(int, base_time.split(":"))
    time = f"{hour % 12 or 12}:{minute:02d}:{transaction_rng.randrange(60):02d} "
    time += "AM" if hour < 12 else "PM"
    return ReceiptData(
        store=store,
        date=date,
        time=time,
        receipt_id=invoice,
        branch="1",
        checkout="1",
        phone=phone,
        fax=f"(646) 555-{identity_rng.randrange(1000, 10000):04d}",
        address=address,
        email="orders@saffrontable.example",
        domain="saffrontable.example",
        items=items,
        subtotal=float(subtotal),
        vat_rate=config.vat_rate,
        vat=float(tax),
        total=float(total),
        barcode=random_barcode(transaction_rng),
        table_service=TableServiceCheck(
            server=transaction_rng.choice(("Mira", "Rowan", "Jules", "Mara")),
            table=f"T{transaction_rng.randint(1, 8)}",
            order_number=transaction_rng.randint(1, 24),
            guests=transaction_rng.randint(1, 5),
            invoice=invoice,
            discount_rate=discount_rate,
            discount=float(discount),
            saved=float(discount),
            vat_included=False,
        ),
    )


def _paid_restaurant_data(
    config: ReceiptConfig,
    catalog: Catalog,
    rng: random.Random,
    *,
    seed: int | None,
) -> ReceiptData:
    """Build a paid table-service check with a selected tip and card auth."""
    base = _restaurant_data(config, catalog, rng)
    assert base.restaurant is not None
    card_rng = random.Random(f"{seed}:restaurant-check:card") if seed is not None else rng
    server = base.restaurant.server
    store = "Cinder Fig Kitchen"
    address = base.address
    date = base.date
    tip_rate = 20
    tip = (Decimal(str(base.subtotal)) * tip_rate / 100).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    paid_check = PaidRestaurantCheck(
        server=server,
        table=base.restaurant.table,
        card_brand="VISA",
        card_last_four=f"{card_rng.randrange(10_000):04d}",
        tip_rate=tip_rate,
        tip=float(tip),
        final_total=float(Decimal(str(base.total)) + tip),
    )
    data = base.model_dump()
    data.update(
        {
            "store": store,
            "address": address,
            "date": date,
            "payment_method": paid_check.card_brand,
            "restaurant": None,
            "paid_restaurant": paid_check,
        }
    )
    return ReceiptData.model_validate(data)


def _retail_data(
    config: ReceiptConfig,
    catalog: Catalog,
    rng: random.Random,
    *,
    seed: int | None,
) -> ReceiptData:
    """Build a settled retail checkout with one tax rate and card tender."""
    if seed is None:
        seed = rng.getrandbits(32)
    merchant_rng = random.Random(f"{seed}:retail:merchant")
    basket_rng = random.Random(f"{seed}:retail:basket")
    checkout_rng = random.Random(f"{seed}:retail:checkout")

    store = catalog.random_store(merchant_rng)
    street_number = merchant_rng.randint(10, 99)
    phone_suffix = merchant_rng.randint(100, 199)
    address = f"{street_number} Lantern Way, Alder Crossing"
    phone = f"(202) 555-{phone_suffix:04d}"
    price_bounds = (149, 4999)
    date = random_us_date(checkout_rng)
    store = store.upper()

    count = basket_rng.randint(config.min_items, config.max_items)
    items: list[LineItem] = []
    products: dict[str, LineItem] = {}
    for name in catalog.sample_products(basket_rng, count):
        name = name.upper()
        if name not in products:
            price = basket_rng.randint(*price_bounds) / 100
            products[name] = LineItem(
                code=random_product_code(basket_rng),
                name=name,
                quantity=1,
                unit_price=price,
                total=price,
                weighed=False,
            )
        items.append(products[name])

    subtotal = sum(Decimal(str(item.total)) for item in items)
    tax = (subtotal * Decimal(str(config.vat_rate))).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    seconds = checkout_rng.randrange(60)
    time = f"{random_time(checkout_rng)}:{seconds:02d}"
    return ReceiptData(
        store=store,
        date=date,
        time=time,
        receipt_id=random_receipt_id(checkout_rng),
        branch=random_branch(checkout_rng),
        checkout=random_checkout(checkout_rng),
        phone=phone,
        fax=phone,
        address=address,
        email="orders@retail.example",
        domain="retail.example",
        items=tuple(items),
        subtotal=float(subtotal),
        vat_rate=config.vat_rate,
        vat=float(tax),
        total=float(subtotal + tax),
        barcode=random_barcode(checkout_rng),
        payment_method=checkout_rng.choice(("VISA", "MASTERCARD")),
        retail=RetailCheckout(
            operator=f"{checkout_rng.randrange(100):02d}",
            card_last_four=f"{checkout_rng.randrange(10_000):04d}",
            approval=f"{checkout_rng.randrange(1_000_000):06d}",
        ),
    )


def _kiosk_data(
    config: ReceiptConfig,
    catalog: Catalog,
    rng: random.Random,
) -> ReceiptData:
    """Build a self-order kiosk ticket with tax already inside the menu prices."""
    store = catalog.random_store(rng)
    street = rng.choice(
        ("Bayfront Avenue", "Marina Walk", "Orchard Turn", "Sentosa Gateway", "Victoria Street")
    )
    address = (
        f"{rng.randint(8, 88)} {street}, "
        f"#0{rng.randint(1, 4)}-{rng.randint(10, 99)}, "
        f"Singapore {rng.randint(100_000, 829_999):06d}"
    )
    phone = f"+65 {rng.randint(6000, 6999)} {rng.randint(1000, 9999)}"
    order_type = rng.choice(("TO STAY", "TO STAY", "TAKE AWAY"))
    transaction_type = "CreditCard Purchase"

    items = _build_items(config, catalog, rng, LayoutPreset.KIOSK)
    modifier_total = sum(mod.total or 0 for item in items for mod in item.modifiers)
    gross = round(sum(item.total for item in items) + modifier_total, 2)
    vat = round(gross * config.vat_rate / (1 + config.vat_rate), 2)
    brand = rng.choice(("MASTER", "VISA"))
    year = rng.randint(2025, 2026)
    month = rng.randint(1, 12)
    day = rng.randint(1, 28)
    date = f"{year}/{month:02d}/{day:02d}"
    time = f"{rng.randint(8, 21):02d}:{rng.randint(0, 59):02d}:{rng.randint(0, 59):02d}"
    store_slug = "".join(char.lower() for char in store if char.isascii() and char.isalnum())
    domain = f"www.{store_slug or 'harbour'}.example"

    return ReceiptData(
        store=store,
        date=date,
        receipt_id=f"{rng.randint(100_000, 999_999)}",
        branch=str(rng.randint(1, 9)),
        checkout=str(rng.randint(1, 6)),
        phone=phone,
        fax=phone,
        address=address,
        email=f"hello@{domain.removeprefix('www.')}",
        domain=domain,
        items=items,
        subtotal=gross,
        vat_rate=config.vat_rate,
        vat=vat,
        total=gross,
        barcode=random_barcode(rng),
        time=time,
        payment_method="MASTERCARD" if brand == "MASTER" else brand,
        kiosk=KioskCheck(
            buzz_number=str(rng.randint(1, 199)),
            order_type=order_type,
            kiosk_ref=f"{rng.randrange(100_000_000):08d}",
            card_brand=brand,
            card_last4=f"{rng.randrange(10_000):04d}",
            approval=f"F{rng.randrange(100_000):05d}",
            merchant_id=f"{rng.randrange(10**15):015d}",
            terminal_id=f"{rng.randrange(100_000_000):08d}",
            transaction_type=transaction_type,
        ),
    )


def _build_items(
    config: ReceiptConfig,
    catalog: Catalog,
    rng: random.Random,
    preset: LayoutPreset,
) -> tuple[LineItem, ...]:
    """Generate realistic line items for the selected template."""
    item_count = rng.randint(config.min_items, config.max_items)
    codes = [random_product_code(rng) for _ in range(item_count)]
    names = catalog.sample_products(rng, item_count)
    if preset is LayoutPreset.FAST_FOOD:
        return _fast_food_items(codes, names, rng)
    return _unit_price_items(codes, names, rng)


def _fast_food_items(
    codes: list[str],
    names: list[str],
    rng: random.Random,
) -> tuple[LineItem, ...]:
    """Generate whole-unit menu items and separate modifier rows for combos."""
    items: list[LineItem] = []
    for code, name in zip(codes, names, strict=True):
        quantity = rng.choice((1, 1, 1, 1, 2, 3))
        combo = name.upper().endswith(" COMBO")
        price = rng.randint(749, 1349) if combo else rng.randint(149, 799)
        modifiers: tuple[ItemModifier, ...] = ()
        if combo:
            side = rng.choice(("Regular Fries", "Side Salad", "Onion Rings"))
            drink = rng.choice(("Fountain Cola", "Lemon Iced Tea", "Lemonade"))
            upgrade = rng.choice((None, None, 50, 75, 100))
            modifiers = (
                ItemModifier(name=side),
                ItemModifier(
                    name=drink if upgrade is None else f"Lg {drink}",
                    total=None if upgrade is None else quantity * upgrade / 100,
                ),
            )
            if rng.random() < 0.45:
                sauce = rng.choice(("BBQ Sauce", "Ranch Dip", "Honey Mustard"))
                modifiers += (ItemModifier(name=sauce),)
        items.append(
            LineItem(
                code=code,
                name=name,
                quantity=quantity,
                unit_price=price / 100,
                total=quantity * price / 100,
                weighed=False,
                modifiers=modifiers,
            ),
        )
    return tuple(items)


def _unit_price_items(
    codes: list[str],
    names: list[str],
    rng: random.Random,
) -> tuple[LineItem, ...]:
    """Build ordinary unit-priced and weighed product rows."""
    prices = [round(rng.uniform(1, 10), 2) for _ in codes]
    quantities = [rng.randint(1, 200) / 100 for _ in codes]
    weighed_prices = [rng.randint(1, 100) / 100 for _ in codes]

    return tuple(
        LineItem(
            code=code,
            name=name,
            quantity=quantity,
            unit_price=price,
            total=round(price * quantity, 2),
            weighed=True,
            weighed_price=weighed_price,
        )
        for code, name, price, quantity, weighed_price in zip(
            codes,
            names,
            prices,
            quantities,
            weighed_prices,
            strict=True,
        )
    )


def _fuel_data(config: ReceiptConfig, *, seed: int) -> ReceiptData:
    """Build a single English fuel fill from independent seeded data streams."""
    merchant_rng = random.Random(f"{seed}:fuel:merchant")
    pump_rng = random.Random(f"{seed}:fuel:pump")
    payment_rng = random.Random(f"{seed}:fuel:payment")
    loyalty_rng = random.Random(f"{seed}:fuel:loyalty")

    brand = merchant_rng.choice(_FUEL_BRANDS)
    city, region, postal = merchant_rng.choice(_FUEL_CITIES)
    phone = random_us_phone(merchant_rng)
    price = pump_rng.randint(2499, 4199) / 1000
    gallons = pump_rng.randint(60, 180) / 10
    grade = pump_rng.choice(_FUEL_GRADES)
    total = (Decimal(str(gallons)) * Decimal(str(price))).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    time = random_time(merchant_rng)
    entry_method = random.Random(f"{seed}:fuel:entry").choice(_FUEL_ENTRY_METHODS)
    trans_type = random.Random(f"{seed}:fuel:trans").choice(_FUEL_TRANS_TYPES)
    points_earned = loyalty_rng.randint(120, 990)
    item = LineItem(
        code=str(payment_rng.randint(1000, 9999)),
        name=grade,
        quantity=gallons,
        unit_price=price,
        total=float(total),
        weighed=False,
    )
    return ReceiptData(
        store=brand,
        date=random_us_date(merchant_rng),
        time=time,
        receipt_id=str(merchant_rng.randint(1_000_000, 9_999_999)),
        branch=str(merchant_rng.randint(1000, 9999)),
        checkout=str(merchant_rng.randint(1, 8)),
        phone=phone,
        fax=phone,
        address=f"{city}, {region} {postal}",
        email="support@fuel.example",
        domain="www.fuel.example",
        items=(item,),
        subtotal=float(total),
        vat_rate=config.vat_rate,
        vat=0.0,
        total=float(total),
        barcode=str(merchant_rng.randint(10**11, 10**12 - 1)),
        payment_method=payment_rng.choice(("VISA", "MASTERCARD", "DEBIT")),
        fuel=FuelCheckout(
            store_number=str(merchant_rng.randint(100000, 999999)),
            city=city,
            region=region,
            postal=postal,
            pump=f"{pump_rng.randint(1, 12):02d}",
            grade=grade,
            gallons=gallons,
            price_per_gallon=price,
            card_last_four=f"{payment_rng.randrange(10_000):04d}",
            terminal=f"00{payment_rng.randint(10**8, 10**9 - 1)}",
            approval=f"{payment_rng.randrange(16**6):06X}",
            trans_type=trans_type,
            entry_method=entry_method,
            points_earned=points_earned,
            points_balance=loyalty_rng.randint(points_earned + 1000, 40000),
        ),
    )


def _warehouse_abbreviation(name: str) -> str:
    """Condense a catalogue name into warehouse shelf-label shorthand."""
    words = [
        _WAREHOUSE_ABBREVIATIONS.get(word.strip(","), word.strip(","))
        for word in name.upper().split()
    ]
    shortened = " ".join(words)
    return shortened if len(shortened) <= 18 else shortened[:18].rstrip()


def _warehouse_data(config: ReceiptConfig, catalog: Catalog, *, seed: int) -> ReceiptData:
    """Build a warehouse-club receipt with two tax classes and a member line."""
    rng = random.Random(f"{seed}:warehouse:checkout")
    brand_rng = random.Random(f"{seed}:warehouse:brand")
    city, street, state_zip = rng.choice(_WAREHOUSE_BRANCHES)
    brand = brand_rng.choice(_WAREHOUSE_BRAND_STARTS) + brand_rng.choice(_WAREHOUSE_BRAND_ENDS)
    profile_id = brand.lower()
    line_count = rng.randint(config.min_items, config.max_items)
    names = catalog.sample_products(rng, line_count)
    codes = [str(rng.randint(100_000, 999_999)) for _ in range(line_count)]
    general_index = rng.randrange(line_count)
    general_name = rng.choice(_WAREHOUSE_GENERAL_MERCHANDISE)
    multiplier_index = rng.randrange(line_count) if line_count >= 6 else None

    items: list[LineItem] = []
    for index, (code, name) in enumerate(zip(codes, names, strict=True)):
        quantity = rng.choice((2, 3)) if index == multiplier_index else 1
        if index == general_index:
            unit_cents = rng.randrange(399, 1999)
            printed_name = general_name
            tax_class: Literal["A", "E"] = "A"
        else:
            unit_cents = rng.randrange(149, 3499)
            printed_name = _warehouse_abbreviation(name)
            tax_class = "E"
        items.append(
            LineItem(
                code=code,
                name=printed_name,
                quantity=quantity,
                unit_price=unit_cents / 100,
                total=quantity * unit_cents / 100,
                weighed=False,
                tax_class=tax_class,
            )
        )

    member_number = str(rng.randint(10**11, 10**12 - 1))
    member_line_total = rng.randrange(500, 4000) / 100
    subtotal = sum(Decimal(str(item.total)) for item in items) + Decimal(str(member_line_total))
    groups = {"A": Decimal("0"), "E": Decimal(str(member_line_total))}
    for item in items:
        if item.tax_class is None:
            raise ValueError("warehouse items need a tax class")
        groups[item.tax_class] += Decimal(str(item.total))

    tax_lines: list[WarehouseTaxLine] = []
    total_tax = Decimal("0")
    for code in ("A", "E"):
        amount = (groups[code] * _WAREHOUSE_TAX_RATES[code]).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        tax_lines.append(
            WarehouseTaxLine(
                code=code, rate=float(_WAREHOUSE_TAX_RATES[code]), amount=float(amount)
            )
        )
        total_tax += amount

    total = subtotal + total_tax
    date = random_us_date(rng)
    time = random_time(rng)
    branch = str(rng.randint(100, 999))
    terminal = str(rng.randint(1, 9))
    transaction = str(rng.randint(100, 999))
    return ReceiptData(
        store=f"{brand} WHOLESALE",
        date=date,
        receipt_id=transaction,
        branch=branch,
        checkout=terminal,
        phone=random_us_phone(rng),
        fax=random_us_phone(rng),
        address=f"{street}\n{city}, {state_zip}",
        email=f"member@{profile_id}.example",
        domain=f"{profile_id}.example",
        items=tuple(items),
        subtotal=float(subtotal),
        vat_rate=float(_WAREHOUSE_TAX_RATES["E"]),
        vat=float(total_tax),
        total=float(total),
        barcode=random_barcode(rng),
        time=time,
        warehouse=WarehouseCheckout(
            profile_id=profile_id,
            member_number=member_number,
            member_line_total=member_line_total,
            item_count=sum(int(item.quantity) for item in items),
            tax_lines=tuple(tax_lines),
            check_member_printed=float(total),
            change=0.0,
            operator=rng.choice(_WAREHOUSE_OPERATORS),
            operator_id=str(rng.randint(1, 99)),
            terminal=terminal,
            transaction=transaction,
        ),
    )


def _pharmacy_data(config: ReceiptConfig, *, seed: int) -> ReceiptData:
    """Build a pharmacy pickup slip with insurance-adjusted totals."""
    identity_rng = random.Random(f"{seed}:pharmacy:identity")
    rx_rng = random.Random(f"{seed}:pharmacy:rx")
    store, street, city_state = identity_rng.choice(_PHARMACY_STORES)
    phone = random_us_phone(identity_rng)
    domain = "".join(char.lower() for char in store if char.isalpha()) + ".example"

    line_count = rx_rng.randint(config.min_items, config.max_items)
    items = tuple(
        LineItem(
            code=random_product_code(rx_rng),
            name=f"{drug} {strength} {form}",
            quantity=float(units := rx_rng.choice((30, 30, 60, 90))),
            unit_price=(unit_cents := rx_rng.randint(10, 150)) / 100,
            total=round(units * unit_cents / 100, 2),
            weighed=False,
            rx_number=str(rx_rng.randint(1_000_000, 9_999_999)),
            days_supply=units,
            refills=rx_rng.choice((0, 0, 1, 2, 3, 5)),
        )
        for drug, strength, form in rx_rng.sample(_PHARMACY_MEDICATIONS, line_count)
    )
    subtotal = sum(Decimal(str(item.total)) for item in items)
    if rx_rng.random() < 0.22:
        plan = "CASH"
        insurance_paid = Decimal("0")
    else:
        plan = rx_rng.choice(_PHARMACY_PLANS)
        coverage = Decimal(str(round(rx_rng.uniform(0.55, 0.90), 2)))
        insurance_paid = (subtotal * coverage).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    total = subtotal - insurance_paid

    month, day, year = map(int, random_us_date(rx_rng).split("/"))
    hour, minute = map(int, random_time(rx_rng).split(":"))
    return ReceiptData(
        store=store,
        date=f"{month:02d}/{day:02d}/{year}",
        time=f"{hour % 12 or 12}:{minute:02d} {'AM' if hour < 12 else 'PM'}",
        receipt_id=str(rx_rng.randint(100_000, 999_999)),
        branch=str(rx_rng.randint(100, 999)),
        checkout=f"{rx_rng.randint(1, 12):02d}",
        phone=phone,
        fax=phone,
        address=f"{street}\n{city_state}",
        email=f"rx@{domain}",
        domain=domain,
        items=items,
        subtotal=float(subtotal),
        vat_rate=0.0,
        vat=0.0,
        total=float(total),
        barcode=random_barcode(rx_rng),
        payment_method=rx_rng.choice(_PHARMACY_CARD_METHODS),
        pharmacy=PharmacyCheckout(
            patient=identity_rng.choice(_PHARMACY_PATIENTS),
            prescriber=identity_rng.choice(_PHARMACY_PRESCRIBERS),
            plan=plan,
            insurance_paid=float(insurance_paid),
            rx_count=len(items),
            pharmacist=identity_rng.choice(_PHARMACY_PHARMACISTS),
            card_last_four=f"{rx_rng.randrange(10_000):04d}",
            approval=f"{rx_rng.randrange(1_000_000):06d}",
        ),
    )


def _bbq_data(config: ReceiptConfig, catalog: Catalog, *, seed: int) -> ReceiptData:
    """Build a cash barbecue restaurant order using the retail product pool."""
    base = _retail_data(config, catalog, random.Random(seed), seed=seed)
    item_rng = random.Random(f"{seed}:bbq:quantities")
    items = tuple(
        item.model_copy(
            update={"quantity": quantity, "total": round(item.unit_price * quantity, 2)}
        )
        for item in base.items
        for quantity in (item_rng.randint(1, 4),)
    )
    subtotal = sum(Decimal(str(item.total)) for item in items)
    tax = (subtotal * Decimal(str(config.vat_rate))).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    return base.model_copy(
        update={
            "items": items,
            "subtotal": float(subtotal),
            "vat": float(tax),
            "total": float(subtotal + tax),
            "payment_method": "Cash",
            "retail": None,
        }
    )
