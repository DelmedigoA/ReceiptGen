"""Deterministic tests for the opt-in semantic transaction pipeline."""

from __future__ import annotations

import io
from collections import defaultdict
from dataclasses import replace

import pytest

from receiptgen.catalog import Catalog
from receiptgen.config import (
    FastFoodConfig,
    LayoutConfig,
    NoiseConfig,
    PhotoConfig,
    ReceiptConfig,
    RotationConfig,
    SemanticConfig,
)
from receiptgen.generator import ReceiptGenerator, generate_receipt
from receiptgen.profiles import load_profiles
from receiptgen.semantics import (
    SemanticTransaction,
    SemanticValidationError,
    TransactionIdentity,
    TransactionLine,
    validate_transaction,
)

_CLEAN = {
    "noise": NoiseConfig(enabled=False),
    "rotation": RotationConfig(enabled=False),
    "photo": PhotoConfig(enabled=False),
}
_US_CONTENT = {
    "language": "english",
    "faker_locale": "en_US",
    "direction": "ltr",
    "max_product_name_length": 26,
    "min_items": 4,
    "max_items": 12,
    "vat_rate": 0.0825,
}
_PRESETS = (
    ("legacy", LayoutConfig.legacy(), {}),
    ("classic", LayoutConfig.classic(), {}),
    ("thermal", LayoutConfig.thermal(), _US_CONTENT),
    ("fast-food", LayoutConfig.fast_food(), {}),
    ("restaurant", LayoutConfig.restaurant(), {}),
)


def _config(layout: LayoutConfig, **kwargs: object) -> ReceiptConfig:
    """Return a fast, clean config with semantic generation enabled."""
    return ReceiptConfig(
        layout=layout,
        semantic=SemanticConfig(enabled=True),
        **_CLEAN,
        **kwargs,
    )


def _as_cents(value: float) -> int:
    """Convert a printed two-decimal float to integer cents."""
    return round(value * 100)


@pytest.mark.parametrize(
    "resource",
    ("hebrew", "english", "english/fast_food", "english/restaurant"),
)
def test_profile_libraries_are_valid(resource: str) -> None:
    """Every bundled library loads, is non-empty, and has unique profile ids."""
    profiles = load_profiles(resource)
    assert profiles
    assert len({profile.profile_id for profile in profiles}) == len(profiles)
    for profile in profiles:
        assert profile.products
        assert all(product.price_cents > 0 for product in profile.products)


@pytest.mark.parametrize(("name", "layout", "content"), _PRESETS)
def test_repeated_products_share_one_unit_price(
    name: str, layout: LayoutConfig, content: dict[str, object]
) -> None:
    """No preset prints the same product at two prices across seeds."""
    for seed in range(10):
        data = generate_receipt(_config(layout, **content), seed=seed).data
        by_name: dict[str, set[int]] = defaultdict(set)
        codes: dict[str, set[str]] = defaultdict(set)
        for item in data.items:
            by_name[item.name].add(_as_cents(item.unit_price))
            codes[item.name].add(item.code)
        for product_name, prices in by_name.items():
            assert len(prices) == 1, (name, seed, product_name, prices)
            assert len(codes[product_name]) == 1, (name, seed, product_name)


@pytest.mark.parametrize(("name", "layout", "content"), _PRESETS)
def test_transaction_amounts_reconcile_in_cents(
    name: str, layout: LayoutConfig, content: dict[str, object]
) -> None:
    """Rows, modifiers, tax, and total reconcile with integer arithmetic."""
    for seed in range(10):
        data = generate_receipt(_config(layout, **content), seed=seed).data
        rows = 0
        for item in data.items:
            rows += _as_cents(item.total)
            rows += sum(
                _as_cents(modifier.total)
                for modifier in item.modifiers
                if modifier.total is not None
            )
        assert rows == _as_cents(data.subtotal), (name, seed)
        rate_bp = round(data.vat_rate * 10_000)
        tax = (2 * rows * rate_bp + 10_000) // (2 * 10_000)
        assert tax == _as_cents(data.vat), (name, seed)
        assert rows + tax == _as_cents(data.total), (name, seed)


def _sample_transaction() -> SemanticTransaction:
    """Build a small valid fast-food transaction for validator tampering tests."""
    profile = load_profiles("english/fast_food")[0]
    identity = TransactionIdentity(
        store=profile.store,
        phone=profile.phone,
        fax=profile.fax,
        address=profile.address,
        email=profile.email,
        domain=profile.domain,
        branch=profile.branch,
        checkout=profile.checkout,
        receipt_id="12345",
        barcode="ABC123",
        date="01/02/2025",
        time="12:30 PM",
        payment_method="VISA",
        order_number="321",
    )
    line = TransactionLine(
        code="7000000000001",
        name="Regular Fries",
        quantity_milli=2000,
        unit_price_cents=349,
        weighed=False,
        total_cents=698,
    )
    return SemanticTransaction(
        profile=profile,
        identity=identity,
        lines=(line,),
        subtotal_cents=698,
        vat_cents=58,
        total_cents=756,
        tender_cents=756,
        change_cents=0,
    )


def test_validator_accepts_a_coherent_transaction() -> None:
    """A fully reconciled transaction validates cleanly."""
    validate_transaction(_sample_transaction())


@pytest.mark.parametrize(
    "change",
    (
        {"lines": (TransactionLine("1", "Regular Fries", 2000, 349, False, 699),)},
        {"subtotal_cents": 699},
        {"vat_cents": 57},
        {"total_cents": 755},
        {"tender_cents": 700},
        {"change_cents": 5},
    ),
)
def test_validator_rejects_broken_arithmetic(change: dict[str, object]) -> None:
    """Tampered row, subtotal, tax, total, tender, and change all fail."""
    with pytest.raises(SemanticValidationError):
        validate_transaction(replace(_sample_transaction(), **change))


def test_validator_rejects_conflicting_repeated_prices() -> None:
    """A repeated product with two unit prices is invalid without a discount."""
    transaction = _sample_transaction()
    second = replace(transaction.lines[0], code="2", unit_price_cents=399, total_cents=798)
    with pytest.raises(SemanticValidationError, match="conflicting unit prices"):
        validate_transaction(replace(transaction, lines=(*transaction.lines, second)))


def test_validator_rejects_identity_outside_the_profile() -> None:
    """Merchant identity must come from the selected profile."""
    transaction = _sample_transaction()
    identity = replace(transaction.identity, store="OTHER STORE")
    with pytest.raises(SemanticValidationError, match="identity field"):
        validate_transaction(replace(transaction, identity=identity))


def test_seed_determinism_and_appearance_independence() -> None:
    """The same seed reproduces data and pixels; appearance toggles only affect pixels."""
    config = _config(LayoutConfig.fast_food())
    first = ReceiptGenerator(config, seed=22).generate()
    second = ReceiptGenerator(config, seed=22).generate()
    assert first.data.as_dict() == second.data.as_dict()
    buffer_one, buffer_two = io.BytesIO(), io.BytesIO()
    first.image.save(buffer_one, format="PNG")
    second.image.save(buffer_two, format="PNG")
    assert buffer_one.getvalue() == buffer_two.getvalue()

    restyled = _config(
        LayoutConfig.fast_food(),
        fast_food=FastFoodConfig(font="courier", stickers=False, edge_print=False),
    )
    assert ReceiptGenerator(restyled, seed=22).generate().data.as_dict() == first.data.as_dict()


@pytest.mark.parametrize(
    ("name", "layout", "content", "resource"),
    (
        ("legacy", LayoutConfig.legacy(), {}, "hebrew"),
        ("thermal", LayoutConfig.thermal(), _US_CONTENT, "english"),
        ("fast-food", LayoutConfig.fast_food(), {}, "english/fast_food"),
        ("restaurant", LayoutConfig.restaurant(), {}, "english/restaurant"),
    ),
)
def test_forced_profile_binds_identity_and_tax(
    name: str, layout: LayoutConfig, content: dict[str, object], resource: str
) -> None:
    """An explicit profile supplies the store, contact block, and tax rate."""
    profile = load_profiles(resource)[-1]
    config = ReceiptConfig(
        layout=layout,
        semantic=SemanticConfig(enabled=True, profile_id=profile.profile_id),
        **_CLEAN,
        **content,
    )
    data = generate_receipt(config, seed=17).data
    assert data.store == profile.store, name
    assert data.phone == profile.phone
    assert data.fax == profile.fax
    assert data.address == profile.address
    assert data.email == profile.email
    assert data.domain == profile.domain
    assert round(data.vat_rate * 10_000) == profile.vat_rate_bp


def test_injected_catalogue_keeps_profile_price_rules() -> None:
    """Custom product names get stable prices while the profile owns identity."""
    catalog = Catalog(products=("Cola A", "Cola A", "Side Salad"), stores=("Custom Shop",))
    config = _config(LayoutConfig.legacy())
    generator = ReceiptGenerator(config, seed=9, catalog=catalog)
    data = generator.generate().data
    assert {item.name for item in data.items} <= set(catalog.products)
    prices = {item.name: item.unit_price for item in data.items}
    assert len(prices) == len({item.name for item in data.items})


def test_issue_repeat_fries_use_the_profile_price() -> None:
    """The Copper Griddle case from issue #1 cannot print two different prices."""
    profile = load_profiles("english/fast_food")[0]
    menu_price = next(
        product.price_cents for product in profile.products if product.name == "Regular Fries"
    )
    config = ReceiptConfig(
        layout=LayoutConfig.fast_food(),
        semantic=SemanticConfig(enabled=True, profile_id=profile.profile_id),
        **_CLEAN,
    )
    for seed in range(30):
        data = generate_receipt(config, seed=seed).data
        fries = (item for item in data.items if item.name == "Regular Fries")
        assert all(_as_cents(item.unit_price) == menu_price for item in fries)


def test_semantic_mode_is_opt_in() -> None:
    """Legacy defaults stay available and do not consume the semantic config."""
    assert ReceiptConfig().semantic is None
    assert SemanticConfig().enabled is False
    data = generate_receipt(seed=20).data
    assert data.items
