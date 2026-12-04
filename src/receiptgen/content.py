"""Build receipt content independently of drawing.

Keeping content generation separate lets layouts reorder sections without
depending on which section ran first. Totals are always derived from the same
items that are printed.
"""

from __future__ import annotations

import random
from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from faker import Faker

from . import cafe_note, closed_bill, grocery_vat, split_seat, tea_bar
from .big_box import build_big_box_data
from .canteen import build_canteen_data
from .catalog import Catalog
from .config import ReceiptConfig
from .identifiers import (
    random_barcode,
    random_branch,
    random_checkout,
    random_date,
    random_payment_method,
    random_product_code,
    random_receipt_id,
    random_telephone,
    random_time,
    random_us_date,
    random_us_phone,
)
from .layout import LayoutPreset
from .models import (
    ComalitoCheck,
    GratuitySuggestion,
    ItemModifier,
    KioskCheck,
    LineItem,
    PaidRestaurantCheck,
    ReceiptData,
    RestaurantCheck,
    RetailCheckout,
    SettledTicketDetails,
    TableServiceCheck,
)

_RECEIPT_BUILDERS = {
    LayoutPreset.SPLIT_SEAT: split_seat.build_data,
    LayoutPreset.GROCERY_VAT: grocery_vat.build_data,
    LayoutPreset.CAFE_NOTE: cafe_note.build_data,
    LayoutPreset.CLOSED_BILL: closed_bill.build_data,
    LayoutPreset.TEA_BAR: tea_bar.build_data,
}


def build_receipt_data(
    config: ReceiptConfig,
    catalog: Catalog | None,
    rng: random.Random,
    preset: LayoutPreset,
    *,
    seed: int | None = None,
) -> ReceiptData:
    """Generate every value needed to draw one receipt.

    The semantic and bilingual layouts use ``seed`` for independent streams.
    Legacy generation keeps its original random draw order.
    """
    if builder := _RECEIPT_BUILDERS.get(preset):
        return builder(config, seed=seed if seed is not None else rng.getrandbits(32))
    if preset is LayoutPreset.CANTEEN_UK:
        return build_canteen_data(config, rng, seed=seed)
    if preset is LayoutPreset.BIG_BOX:
        return build_big_box_data(config, seed if seed is not None else rng.getrandbits(32))
    if preset is LayoutPreset.PRODUCE or (config.semantic is not None and config.semantic.enabled):
        from .semantics import build_semantic_data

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
    if preset in (LayoutPreset.KIOSK, LayoutPreset.KIOSK_HEBREW):
        return _kiosk_data(config, catalog, rng, hebrew=preset is LayoutPreset.KIOSK_HEBREW)
    if preset in (LayoutPreset.RESTAURANT_CHECK, LayoutPreset.RESTAURANT_CHECK_HEBREW):
        return _paid_restaurant_data(config, catalog, rng, preset, seed=seed)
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

    english = preset in (LayoutPreset.THERMAL, LayoutPreset.FAST_FOOD)
    hebrew_fast_food = preset is LayoutPreset.FAST_FOOD_HEBREW
    store = catalog.random_store(rng)
    phone = random_us_phone(rng) if english else random_telephone(rng)
    fax = random_us_phone(rng) if english else random_telephone(rng)
    address = fake.address().replace("(", "").replace(")", "")
    if preset is LayoutPreset.THERMAL:
        address = address.replace("\n", ", ")
    email = fake.ascii_company_email()
    domain = fake.domain_name()
    receipt_id = random_receipt_id(rng)
    branch = random_branch(rng)
    checkout = random_checkout(rng)
    if english:
        date = random_us_date(rng)
        time: str | None = random_time(rng)
        payment_method: str | None = random_payment_method(rng)
    else:
        date = random_date(rng)
        time = random_time(rng) if hebrew_fast_food else None
        payment_method = random_payment_method(rng) if hebrew_fast_food else None

    items = _build_items(config, catalog, rng, preset)
    modifier_total = sum(mod.total or 0 for item in items for mod in item.modifiers)
    subtotal = round(sum(item.total for item in items) + modifier_total, 2)
    vat = round(subtotal * config.vat_rate, 2)
    total = round(subtotal + vat, 2)
    barcode = random_barcode(rng)
    order_number = None
    if preset in (LayoutPreset.FAST_FOOD, LayoutPreset.FAST_FOOD_HEBREW):
        order_number = str(rng.randint(100, 999))
        hours, minutes = (time or "12:00").split(":")
        hour = int(hours)
        if hebrew_fast_food:
            time = f"{hours}:{minutes}:{rng.randrange(60):02d}"
        else:
            time = (
                f"{hour % 12 or 12:02d}:{minutes}:{rng.randrange(60):02d} "
                f"{'AM' if hour < 12 else 'PM'}"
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
    hebrew = config.language == "hebrew"

    if hebrew:
        store = catalog.random_store(identity_rng)
        address = f"רחוב האורן {identity_rng.randint(10, 89)}\nתל אביב"
        phone = (
            f"03-{identity_rng.randrange(100, 1000):03d}-{identity_rng.randrange(1000, 10000):04d}"
        )
        servers = ("מירה", "נועה", "יעל", "תמר", "דנה")
        customer_names = ("יעל כהן", "נועה לוי", "דנה מזרחי", "מיכל רז", "ליה ברק")
    else:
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
                name=name if hebrew else name.title(),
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
    if hebrew:
        created_at = start.strftime("%d/%m/%Y %H:%M:%S")
        settled_at = settled.strftime("%d/%m/%Y %H:%M:%S")
        printed_date = settled.strftime("%d/%m/%Y")
        time = settled.strftime("%H:%M:%S")
    else:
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
    if config.language == "english":
        street = rng.choice(("Lantern Road", "Clover Walk", "Fable Lane"))
        city = "Singapore 000000"
    else:
        street = rng.choice(("רחוב הגפן", "דרך התמר", "רחוב הארז"))
        city = "ישראל"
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
    hebrew = config.language == "hebrew"

    if hebrew:
        store = catalog.random_store(identity_rng)
        address = f"רחוב אחד העם {identity_rng.randint(10, 89)}\nתל אביב - יפו"
        phone = (
            f"03-{identity_rng.randrange(100, 1000):03d}-{identity_rng.randrange(1000, 10000):04d}"
        )
        month = date_rng.randint(1, 12)
        day = date_rng.randint(1, 28)
        year = date_rng.randint(2025, 2026)
        date = f"{day:02d}/{month:02d}/{year}"
    else:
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
        if hebrew:
            if any(term in name for term in ("לימונדה", "תה נענע")):
                cents = basket_rng.randrange(1200, 2201, 100)
            elif any(term in name for term in ("לחם", "פוקאצ׳ה")):
                cents = basket_rng.randrange(1800, 3001, 100)
            elif any(term in name for term in ("סלט", "חציל", "כרובית")):
                cents = basket_rng.randrange(3200, 4901, 100)
            elif any(term in name for term in ("מלבי", "ברולה", "מוס שוקולד")):
                cents = basket_rng.randrange(2800, 4301, 100)
            else:
                cents = basket_rng.randrange(5400, 8901, 100)
        else:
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
    discount_rate = 15 if hebrew else 50
    discount = (subtotal * discount_rate / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    taxable = subtotal - discount
    if hebrew:
        tax = (
            taxable * Decimal(str(config.vat_rate)) / (1 + Decimal(str(config.vat_rate)))
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        total = taxable
    else:
        tax = (taxable * Decimal(str(config.vat_rate))).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        total = taxable + tax
    invoice = str(transaction_rng.randint(1000, 9999))
    base_time = random_time(transaction_rng)
    hour, minute = map(int, base_time.split(":"))
    time = (
        f"{hour % 12 or 12}:{minute:02d}:{transaction_rng.randrange(60):02d} "
        f"{'AM' if hour < 12 else 'PM'}"
        if not hebrew
        else f"{hour:02d}:{minute:02d}:{transaction_rng.randrange(60):02d}"
    )
    return ReceiptData(
        store=store,
        date=date,
        time=time,
        receipt_id=invoice,
        branch="1",
        checkout="1",
        phone=phone,
        fax=(
            f"03-{identity_rng.randrange(100, 1000):03d}-{identity_rng.randrange(1000, 10000):04d}"
            if hebrew
            else f"(646) 555-{identity_rng.randrange(1000, 10000):04d}"
        ),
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
            server=transaction_rng.choice(("מירה", "נועה", "יעל", "תמר"))
            if hebrew
            else transaction_rng.choice(("Mira", "Rowan", "Jules", "Mara")),
            table=f"T{transaction_rng.randint(1, 8)}",
            order_number=transaction_rng.randint(1, 24),
            guests=transaction_rng.randint(1, 5),
            invoice=invoice,
            discount_rate=discount_rate,
            discount=float(discount),
            saved=float(discount),
            vat_included=hebrew,
        ),
    )


def _paid_restaurant_data(
    config: ReceiptConfig,
    catalog: Catalog,
    rng: random.Random,
    preset: LayoutPreset,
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
    if preset is LayoutPreset.RESTAURANT_CHECK_HEBREW:
        server = card_rng.choice(("אורי לוי", "נועה כהן", "מיה פרץ", "איתן ברק"))
        store = base.store
        address = "750 דרך הפנס\nעמק הארז, קליפורניה 00000"
        month, day, year = map(int, base.date.split("/"))
        date = f"{day:02d}.{month:02d}.{year:02d}"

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
    hebrew = config.language == "hebrew"
    if hebrew:
        address = f"דרך האורן {street_number}"
        phone = f"03-000-{phone_suffix:04d}"
        price_bounds = (490, 12_990)
        date = random_date(checkout_rng)
    else:
        address = f"{street_number} Lantern Way, Alder Crossing"
        phone = f"(202) 555-{phone_suffix:04d}"
        price_bounds = (149, 4999)
        date = random_us_date(checkout_rng)
        store = store.upper()

    count = basket_rng.randint(config.min_items, config.max_items)
    items: list[LineItem] = []
    products: dict[str, LineItem] = {}
    for name in catalog.sample_products(basket_rng, count):
        name = name if hebrew else name.upper()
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
    *,
    hebrew: bool,
) -> ReceiptData:
    """Build a self-order kiosk ticket with tax already inside the menu prices."""
    store = catalog.random_store(rng)
    if hebrew:
        fake = Faker(config.faker_locale)
        fake.seed_instance(rng.getrandbits(32))
        address = fake.address().replace("(", "").replace(")", "").replace("\n", ", ")
        phone = random_telephone(rng)
        order_type = rng.choice(("לאכילה במקום", "לקחת"))
        transaction_type = "רכישה באשראי"
    else:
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

    preset = LayoutPreset.KIOSK_HEBREW if hebrew else LayoutPreset.KIOSK
    items = _build_items(config, catalog, rng, preset)
    modifier_total = sum(mod.total or 0 for item in items for mod in item.modifiers)
    gross = round(sum(item.total for item in items) + modifier_total, 2)
    vat = round(gross * config.vat_rate / (1 + config.vat_rate), 2)
    brand = rng.choice(("MASTER", "VISA"))
    year = rng.randint(2025, 2026)
    month = rng.randint(1, 12)
    day = rng.randint(1, 28)
    date = f"{year}/{month:02d}/{day:02d}" if not hebrew else f"{day:02d}/{month:02d}/{year}"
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
    if preset is LayoutPreset.LEGACY:
        return _legacy_items(codes, names, rng)
    if preset is LayoutPreset.THERMAL:
        return _thermal_items(codes, names, rng)
    if preset is LayoutPreset.FAST_FOOD:
        return _fast_food_items(codes, names, rng)
    if preset is LayoutPreset.FAST_FOOD_HEBREW:
        return _hebrew_fast_food_items(codes, names, rng)
    return _classic_items(codes, names, rng)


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


def _hebrew_fast_food_items(
    codes: list[str],
    names: list[str],
    rng: random.Random,
) -> tuple[LineItem, ...]:
    """Generate RTL menu items with Hebrew combo modifiers and shekel prices."""
    items: list[LineItem] = []
    for code, name in zip(codes, names, strict=True):
        quantity = rng.choice((1, 1, 1, 1, 2, 3))
        combo = name.endswith("קומבו")
        price = rng.randint(3990, 6990) if combo else rng.randint(1490, 3490)
        modifiers: tuple[ItemModifier, ...] = ()
        if combo:
            side = rng.choice(("צ׳יפס רגיל", "סלט צד", "טבעות בצל"))
            drink = rng.choice(("קולה", "תה קר לימון", "לימונדה"))
            upgrade = rng.choice((None, None, 500, 700, 900))
            modifiers = (
                ItemModifier(name=side),
                ItemModifier(
                    name=drink if upgrade is None else f"גדול {drink}",
                    total=None if upgrade is None else quantity * upgrade / 100,
                ),
            )
            if rng.random() < 0.45:
                sauce = rng.choice(("רוטב ברביקיו", "רוטב שום", "חרדל דבש"))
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


def _classic_items(
    codes: list[str],
    names: list[str],
    rng: random.Random,
) -> tuple[LineItem, ...]:
    """Keep the unit-table style of the single-receipt implementation."""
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


def _thermal_items(
    codes: list[str],
    names: list[str],
    rng: random.Random,
) -> tuple[LineItem, ...]:
    """Build unit-priced grocery rows with a few weighed produce rows.

    US thermal receipts mostly print whole-unit quantities. A small share of
    weighed produce keeps the layout honest without making every row a scale
    label.
    """
    items: list[LineItem] = []
    for code, name in zip(codes, names, strict=True):
        weighed = rng.random() < 0.12
        if weighed:
            quantity = round(rng.uniform(0.3, 2.2), 2)
            unit_price = round(rng.uniform(1.29, 6.99), 2)
            weighed_price: float | None = unit_price
        else:
            quantity = float(rng.choices((1, 2, 3), weights=(0.7, 0.22, 0.08))[0])
            unit_price = round(rng.uniform(0.79, 12.99), 2)
            weighed_price = None

        items.append(
            LineItem(
                code=code,
                name=name,
                quantity=quantity,
                unit_price=unit_price,
                total=round(quantity * unit_price, 2),
                weighed=weighed,
                weighed_price=weighed_price,
            )
        )
    return tuple(items)


def _legacy_items(
    codes: list[str],
    names: list[str],
    rng: random.Random,
) -> tuple[LineItem, ...]:
    """Mix weighed produce and unit-priced goods with realistic prices."""
    items: list[LineItem] = []
    for code, name in zip(codes, names, strict=True):
        weighed = rng.random() > 0.45
        if weighed:
            quantity = round(rng.uniform(0.1, 2.5), 3)
            unit_price = round(rng.uniform(4, 40), 2)
            weighed_price: float | None = unit_price
        else:
            quantity = float(rng.randint(1, 5))
            unit_price = round(rng.uniform(0.5, 100), 2)
            weighed_price = None

        items.append(
            LineItem(
                code=code,
                name=name,
                quantity=quantity,
                unit_price=unit_price,
                total=round(quantity * unit_price, 2),
                weighed=weighed,
                weighed_price=weighed_price,
            )
        )
    return tuple(items)
