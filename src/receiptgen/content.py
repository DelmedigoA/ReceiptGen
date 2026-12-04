"""Build receipt content independently of drawing.

Keeping content generation separate lets layouts reorder sections without
depending on which section ran first. Totals are always derived from the same
items that are printed.
"""

from __future__ import annotations

import random
from decimal import ROUND_HALF_UP, Decimal

from faker import Faker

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
    GratuitySuggestion,
    ItemModifier,
    KioskCheck,
    LineItem,
    ReceiptData,
    RestaurantCheck,
)


def build_receipt_data(
    config: ReceiptConfig,
    catalog: Catalog | None,
    rng: random.Random,
    preset: LayoutPreset,
    *,
    seed: int | None = None,
) -> ReceiptData:
    """Generate every value needed to draw one receipt.

    The ``seed`` keyword is used by the semantic path. Legacy generation keeps
    its original random draw order.
    """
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
    if preset is LayoutPreset.RESTAURANT:
        return _restaurant_data(config, catalog, rng)
    if preset in (LayoutPreset.KIOSK, LayoutPreset.KIOSK_HEBREW):
        return _kiosk_data(config, catalog, rng, hebrew=preset is LayoutPreset.KIOSK_HEBREW)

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
    if preset is LayoutPreset.KIOSK:
        return _fast_food_items(codes, names, rng)
    if preset is LayoutPreset.KIOSK_HEBREW:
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
