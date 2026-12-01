"""Profile-backed transactions with integer-cent arithmetic and validation.

One merchant profile supplies identity, menu, prices, and combo rules. The
produce preset uses this by default and other presets can opt in.
"""

from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass
from typing import Literal

from .catalog import Catalog
from .config import ReceiptConfig
from .identifiers import (
    random_barcode,
    random_date,
    random_payment_method,
    random_receipt_id,
    random_time,
    random_us_date,
)
from .layout import LayoutPreset
from .models import (
    GratuitySuggestion,
    ItemModifier,
    LineItem,
    ProduceCheckout,
    ReceiptData,
    RestaurantCheck,
)
from .profiles import MenuProduct, MerchantProfile, profiles_for_preset


def _round_half_up(numerator: int, denominator: int) -> int:
    """Divide two integers and round halves away from zero."""
    return (2 * numerator + denominator) // (2 * denominator)


def _stable_int(text: str) -> int:
    """Return a deterministic, process-independent integer for a product name."""
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")


def _code_for(name: str) -> str:
    """Derive a stable 13-digit product code from a product name."""
    return f"7{_stable_int(name) % 10**12:012d}"


class SemanticValidationError(ValueError):
    """Raised when a transaction cannot reconcile its own printed values."""


@dataclass(frozen=True, slots=True)
class TransactionModifier:
    """An included or paid child row attached to a parent line."""

    name: str
    price_cents: int = 0


@dataclass(frozen=True, slots=True)
class TransactionLine:
    """One transaction row, with quantity in thousandths of a unit."""

    code: str
    name: str
    quantity_milli: int
    unit_price_cents: int
    weighed: bool
    total_cents: int
    modifiers: tuple[TransactionModifier, ...] = ()
    discount_cents: int = 0
    category: Literal["produce", "staple"] | None = None

    @property
    def quantity(self) -> float:
        """Return the quantity as it is printed on the receipt."""
        return self.quantity_milli / 1000

    def expected_total_cents(self) -> int:
        """Compute the row total from identity, quantity, and explicit discount."""
        gross = _round_half_up(self.quantity_milli * self.unit_price_cents, 1000)
        return gross - self.discount_cents

    def modifier_charge_cents(self) -> int:
        """Compute the total charge of this row's modifiers for its quantity."""
        return sum(
            _round_half_up(modifier.price_cents * self.quantity_milli, 1000)
            for modifier in self.modifiers
        )


@dataclass(frozen=True, slots=True)
class TransactionIdentity:
    """Merchant and transaction identifiers bound to one profile."""

    store: str
    phone: str
    fax: str
    address: str
    email: str
    domain: str
    branch: str
    checkout: str
    receipt_id: str
    barcode: str
    date: str
    time: str | None
    payment_method: str | None
    order_number: str | None
    restaurant: RestaurantCheck | None = None


@dataclass(frozen=True, slots=True)
class SemanticTransaction:
    """A validated transaction that is the single source for image and JSON."""

    profile: MerchantProfile
    identity: TransactionIdentity
    lines: tuple[TransactionLine, ...]
    subtotal_cents: int
    vat_cents: int
    total_cents: int
    tender_cents: int | None = None
    change_cents: int | None = None

    @property
    def vat_rate_bp(self) -> int:
        """Return the profile's tax rate in basis points."""
        return self.profile.vat_rate_bp


def validate_transaction(transaction: SemanticTransaction) -> None:
    """Check every arithmetic and identity invariant before rendering.

    Args:
        transaction: The transaction to validate.

    Raises:
        SemanticValidationError: If any row, total, payment, or identity field
            does not reconcile with its source values.
    """
    if not transaction.lines:
        raise SemanticValidationError("a transaction needs at least one line")

    for line in transaction.lines:
        if line.quantity_milli <= 0:
            raise SemanticValidationError(f"non-positive quantity for {line.name!r}")
        if line.unit_price_cents < 0 or line.discount_cents < 0:
            raise SemanticValidationError(f"negative money value for {line.name!r}")
        if any(modifier.price_cents < 0 for modifier in line.modifiers):
            raise SemanticValidationError(f"negative modifier charge for {line.name!r}")
        if line.total_cents != line.expected_total_cents():
            raise SemanticValidationError(f"row total mismatch for {line.name!r}")

    prices: dict[str, set[int]] = {}
    discounts: dict[str, set[int]] = {}
    for line in transaction.lines:
        prices.setdefault(line.name, set()).add(line.unit_price_cents)
        if line.discount_cents:
            discounts.setdefault(line.name, set()).add(line.discount_cents)
    for name, values in prices.items():
        if len(values) > 1 and not discounts.get(name):
            raise SemanticValidationError(
                f"repeated product {name!r} has conflicting unit prices and no discount"
            )

    subtotal = sum(line.total_cents + line.modifier_charge_cents() for line in transaction.lines)
    if subtotal != transaction.subtotal_cents:
        raise SemanticValidationError("subtotal does not match the printed rows")
    tax = _round_half_up(subtotal * transaction.vat_rate_bp, 10_000)
    if tax != transaction.vat_cents:
        raise SemanticValidationError("tax does not match the profile rate")
    if subtotal + transaction.vat_cents != transaction.total_cents:
        raise SemanticValidationError("total does not equal subtotal plus tax")
    if transaction.tender_cents is not None:
        if transaction.tender_cents < transaction.total_cents:
            raise SemanticValidationError("tender is less than the total")
        if transaction.change_cents != transaction.tender_cents - transaction.total_cents:
            raise SemanticValidationError("change does not equal tender minus total")
    elif transaction.change_cents not in (None, 0):
        raise SemanticValidationError("change was recorded without a tender")

    profile = transaction.profile
    identity = transaction.identity
    for field in ("store", "phone", "fax", "address", "email", "domain", "branch", "checkout"):
        if getattr(identity, field) != getattr(profile, field):
            raise SemanticValidationError(f"identity field {field!r} is not from the profile")


def to_receipt_data(transaction: SemanticTransaction, config: ReceiptConfig) -> ReceiptData:
    """Convert a validated transaction into the existing ReceiptData shape.

    Args:
        transaction: A transaction that has passed :func:`validate_transaction`.
        config: Receipt settings supplying the unchanged printed layout rules.

    Returns:
        Receipt data whose values all come from the transaction.
    """
    if any(line.discount_cents for line in transaction.lines):
        raise SemanticValidationError("discounts cannot be rendered without a discount row")
    identity = transaction.identity
    items = tuple(
        LineItem(
            code=line.code,
            name=line.name,
            quantity=line.quantity,
            unit_price=line.unit_price_cents / 100,
            total=line.total_cents / 100,
            weighed=line.weighed,
            weighed_price=line.unit_price_cents / 100 if line.weighed else None,
            modifiers=tuple(
                ItemModifier(
                    name=modifier.name,
                    total=None
                    if modifier.price_cents == 0
                    else _round_half_up(modifier.price_cents * line.quantity_milli, 1000) / 100,
                )
                for modifier in line.modifiers
            ),
            category=line.category,
            weight_unit="lb" if line.category == "produce" and line.weighed else None,
        )
        for line in transaction.lines
    )
    return ReceiptData(
        store=identity.store,
        date=identity.date,
        receipt_id=identity.receipt_id,
        branch=identity.branch,
        checkout=identity.checkout,
        phone=identity.phone,
        fax=identity.fax,
        address=identity.address,
        email=identity.email,
        domain=identity.domain,
        items=items,
        subtotal=transaction.subtotal_cents / 100,
        vat_rate=transaction.vat_rate_bp / 10_000,
        vat=transaction.vat_cents / 100,
        total=transaction.total_cents / 100,
        barcode=identity.barcode,
        time=identity.time,
        payment_method=identity.payment_method,
        order_number=identity.order_number,
        restaurant=identity.restaurant,
        produce=_produce_checkout(transaction),
    )


def _us_clock(hour: int, minute: int = 0) -> str:
    """Format a compact 12-hour time for the market receipt."""
    return f"{hour % 12 or 12}:{minute:02d}{'AM' if hour < 12 else 'PM'}"


def _produce_checkout(transaction: SemanticTransaction) -> ProduceCheckout | None:
    """Expose market hours and the same cash values used by the validator."""
    hours = transaction.profile.hours
    tender = transaction.tender_cents
    change = transaction.change_cents
    if hours is None or tender is None or change is None:
        return None
    return ProduceCheckout(
        profile_id=transaction.profile.profile_id,
        cashier=random.Random(f"{transaction.identity.barcode}:produce:cashier").choice(
            ("Finch, Casey", "Reed, Morgan", "Palmer, Robin", "Vale, Ellis", "Frost, Jules")
        ),
        hours=f"OPEN {_us_clock(hours.opens)} TO {_us_clock(hours.closes)} DAILY",
        item_count=sum(
            1 if line.weighed else line.quantity_milli // 1000 for line in transaction.lines
        ),
        cash_tendered=tender / 100,
        change=change / 100,
    )


def _choose_profile(config: ReceiptConfig, seed: int, preset: LayoutPreset) -> MerchantProfile:
    """Select the requested profile, or choose one from the seed."""
    profiles = profiles_for_preset(preset)
    requested = config.semantic.profile_id if config.semantic else None
    if requested is not None:
        for profile in profiles:
            if profile.profile_id == requested:
                return profile
        raise ValueError(f"no merchant profile named {requested!r} for {preset.value}")
    return random.Random(f"{seed}:semantic:profile").choice(profiles)


def _injected_menu(
    config: ReceiptConfig, catalog: Catalog, profile: MerchantProfile, preset: LayoutPreset
) -> tuple[MenuProduct, ...]:
    """Build a menu from an injected catalogue using the profile's price rules."""
    names = tuple(
        name for name in catalog.products if 0 < len(name) < config.max_product_name_length
    )
    profile_products = {product.name: product for product in profile.products}
    if names and all(name in profile_products for name in names):
        return profile.products

    lower, upper = profile.default_price_bounds_cents
    grocery = preset in (LayoutPreset.LEGACY, LayoutPreset.CLASSIC, LayoutPreset.THERMAL)
    products = []
    for name in names:
        known = profile_products.get(name)
        price = known.price_cents if known else lower + _stable_int(name) % (upper - lower + 1)
        weighed = known.weighed if known else grocery and bool(_stable_int(name) & 1)
        products.append(MenuProduct(name=name, price_cents=price, weighed=weighed))
    return tuple(products) or profile.products


def _identity(
    config: ReceiptConfig,
    profile: MerchantProfile,
    preset: LayoutPreset,
    rng: random.Random,
    total_cents: int,
    subtotal_cents: int,
) -> TransactionIdentity:
    """Build merchant and transaction identifiers seeded independently of drawing."""
    receipt_id = random_receipt_id(rng)
    barcode = random_barcode(rng)
    english = preset in (LayoutPreset.THERMAL, LayoutPreset.FAST_FOOD, LayoutPreset.RESTAURANT)
    if preset is LayoutPreset.RESTAURANT:
        month, day, year = map(int, random_us_date(rng).split("/"))
        hour, minute = map(int, random_time(rng).split(":"))
        date = f"{month}/{day}/{year % 100:02d}"
        time = f"{hour % 12 or 12}:{minute:02d} {'AM' if hour < 12 else 'PM'}"
        payment_method = None
        order_number = None
        table = rng.choice(("", "", "Bar ", "Patio "))
        suggestions = tuple(
            GratuitySuggestion(
                rate=rate,
                tip=_round_half_up(subtotal_cents * rate, 100) / 100,
                total=(total_cents + _round_half_up(subtotal_cents * rate, 100)) / 100,
            )
            for rate in (18, 20, 22)
        )
        restaurant = RestaurantCheck(
            server=rng.choice(("Ellis M", "Iris K", "Jules T", "Mara V", "Rowan P")),
            table=f"{table}{rng.randint(1, 24)}",
            suggested_gratuity=suggestions,
        )
    elif preset is LayoutPreset.PRODUCE:
        hours = profile.hours
        assert hours is not None
        date = random_us_date(rng).replace("/", "-")
        time = _us_clock(rng.randrange(hours.opens, hours.closes), rng.randrange(60))
        payment_method = "CASH"
        order_number = None
        restaurant = None
    elif english:
        date = random_us_date(rng)
        time = random_time(rng)
        payment_method = random_payment_method(rng)
        order_number = None
        restaurant = None
        if preset is LayoutPreset.FAST_FOOD:
            hours, minutes = (time or "12:00").split(":")
            hour = int(hours)
            time = (
                f"{hour % 12 or 12:02d}:{minutes}:{rng.randrange(60):02d} "
                f"{'AM' if hour < 12 else 'PM'}"
            )
            order_number = str(rng.randint(100, 999))
    else:
        date = random_date(rng)
        time = None
        payment_method = None
        order_number = None
        restaurant = None

    return TransactionIdentity(
        store=profile.store,
        phone=profile.phone,
        fax=profile.fax,
        address=profile.address,
        email=profile.email,
        domain=profile.domain,
        branch=profile.branch,
        checkout=profile.checkout,
        receipt_id=receipt_id,
        barcode=barcode,
        date=date,
        time=time,
        payment_method=payment_method,
        order_number=order_number,
        restaurant=restaurant,
    )


def _semantic_lines(
    config: ReceiptConfig, profile: MerchantProfile, menu: tuple[MenuProduct, ...], seed: int
) -> list[TransactionLine]:
    """Draw general purchases and optional combos from a semantic menu."""
    item_rng = random.Random(f"{seed}:semantic:items")
    combo_rng = random.Random(f"{seed}:semantic:combos")
    lines: list[TransactionLine] = []
    for _ in range(item_rng.randint(config.min_items, config.max_items)):
        item = item_rng.choice(menu)
        if item.weighed:
            quantity_milli = item_rng.randint(100, 2500)
        else:
            quantity_milli = item_rng.choice((1000, 1000, 1000, 2000, 3000))
        modifiers: tuple[TransactionModifier, ...] = ()
        rule = next((rule for rule in profile.combos if rule.parent == item.name), None)
        if rule is not None:
            modifiers = tuple(TransactionModifier(name=name) for name in rule.components)
            if rule.upgrades and combo_rng.random() < 0.5:
                upgrade = combo_rng.choice(rule.upgrades)
                modifiers += (
                    TransactionModifier(name=upgrade.name, price_cents=upgrade.price_cents),
                )
        lines.append(
            TransactionLine(
                code=_code_for(item.name),
                name=item.name,
                quantity_milli=quantity_milli,
                unit_price_cents=item.price_cents,
                weighed=item.weighed,
                total_cents=_round_half_up(quantity_milli * item.price_cents, 1000),
                modifiers=modifiers,
            )
        )
    return lines


def _produce_lines(
    config: ReceiptConfig, profile: MerchantProfile, seed: int
) -> list[TransactionLine]:
    """Draw the required produce and pantry quotas from distinct product pools."""
    count_rng = random.Random(f"{seed}:produce:count")
    basket_rng = random.Random(f"{seed}:produce:basket")
    quantity_rng = random.Random(f"{seed}:produce:quantity")
    line_count = count_rng.randint(config.min_items, config.max_items)
    produce_count = (
        1 if line_count < 3 else basket_rng.randint((3 * line_count + 4) // 5, 4 * line_count // 5)
    )
    weighed_count = basket_rng.randint(produce_count // 2 + 1, produce_count)
    products: list[MenuProduct] = []
    for produce, weighed, count in (
        (True, True, weighed_count),
        (True, False, produce_count - weighed_count),
        (False, False, line_count - produce_count),
    ):
        pool = [
            item for item in profile.products if (item.produce, item.weighed) == (produce, weighed)
        ]
        distinct_count = min(len(pool), count)
        products.extend(basket_rng.sample(pool, distinct_count))
        products.extend(basket_rng.choices(pool, k=count - distinct_count))
    basket_rng.shuffle(products)

    lines = []
    for item in products:
        quantity_milli = (
            10 * quantity_rng.randint(35, 300)
            if item.weighed
            else 1000 * quantity_rng.choice((1, 1, 1, 1, 2, 3))
        )
        lines.append(
            TransactionLine(
                code=_code_for(item.name),
                name=item.name,
                quantity_milli=quantity_milli,
                unit_price_cents=item.price_cents,
                weighed=item.weighed,
                total_cents=_round_half_up(quantity_milli * item.price_cents, 1000),
                category="produce" if item.produce else "staple",
            )
        )
    return lines


def build_semantic_data(
    config: ReceiptConfig,
    catalog: Catalog | None,
    seed: int,
    preset: LayoutPreset,
) -> ReceiptData:
    """Build a coherent receipt from one merchant profile and its price rules.

    Args:
        config: Validated receipt settings, including the semantic options.
        catalog: Catalogue used to detect injected product names for older presets.
        seed: Receipt seed used to derive isolated random streams.
        preset: Layout preset, which selects the merchant family.

    Returns:
        Validated receipt data ready to render and serialize.
    """
    profile = _choose_profile(config, seed, preset)
    if preset is LayoutPreset.PRODUCE:
        lines = _produce_lines(config, profile, seed)
    else:
        if catalog is None:
            raise ValueError(f"{preset.value} requires a product and store catalogue")
        menu = _injected_menu(config, catalog, profile, preset)
        lines = _semantic_lines(config, profile, menu, seed)

    subtotal = sum(line.total_cents + line.modifier_charge_cents() for line in lines)
    vat = _round_half_up(subtotal * profile.vat_rate_bp, 10_000)
    total = subtotal + vat
    unpaid = preset is LayoutPreset.RESTAURANT
    tender_cents = (total + 499) // 500 * 500 if preset is LayoutPreset.PRODUCE else total
    transaction = SemanticTransaction(
        profile=profile,
        identity=_identity(
            config, profile, preset, random.Random(f"{seed}:semantic:identity"), total, subtotal
        ),
        lines=tuple(lines),
        subtotal_cents=subtotal,
        vat_cents=vat,
        total_cents=total,
        tender_cents=None if unpaid else tender_cents,
        change_cents=None if unpaid else tender_cents - total,
    )
    validate_transaction(transaction)
    return to_receipt_data(transaction, config)
