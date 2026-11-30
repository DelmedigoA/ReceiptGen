"""Build receipt content independently of drawing.

Keeping content generation separate lets layouts reorder sections without
depending on which section ran first. Totals are always derived from the same
items that are printed.
"""

from __future__ import annotations

import random

from faker import Faker

from .catalog import Catalog
from .config import ReceiptConfig
from .identifiers import (
    random_barcode,
    random_branch,
    random_checkout,
    random_date,
    random_product_code,
    random_receipt_id,
    random_telephone,
)
from .layout import LayoutPreset
from .models import LineItem, ReceiptData


def build_receipt_data(
    config: ReceiptConfig,
    catalog: Catalog,
    rng: random.Random,
    preset: LayoutPreset,
) -> ReceiptData:
    """Generate every value needed to draw one receipt."""
    fake = Faker(config.faker_locale)
    fake.seed_instance(rng.getrandbits(32))

    store = catalog.random_store(rng)
    phone = random_telephone(rng)
    fax = random_telephone(rng)
    address = fake.address().replace("(", "").replace(")", "")
    email = fake.ascii_company_email()
    domain = fake.domain_name()
    receipt_id = random_receipt_id(rng)
    branch = random_branch(rng)
    checkout = random_checkout(rng)
    date = random_date(rng)

    items = _build_items(config, catalog, rng, preset)
    subtotal = round(sum(item.total for item in items), 2)
    vat = round(subtotal * config.vat_rate, 2)
    total = round(subtotal + vat, 2)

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
        barcode=random_barcode(rng),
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
    return _classic_items(codes, names, rng)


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
