"""Printed identifiers: formats and seeded determinism."""

from __future__ import annotations

import random
import re

from receiptgen import identifiers


def test_formats() -> None:
    rng = random.Random(1)
    assert re.fullmatch(r"\d{2}/\d{2}/\d{4}", identifiers.random_date(rng))
    assert re.fullmatch(r"0\d-\d{7}", identifiers.random_telephone(rng))
    assert re.fullmatch(r"7\d{12}", identifiers.random_product_code(rng))
    assert re.fullmatch(r"\d{16}", identifiers.random_barcode(rng))
    assert re.fullmatch(r"\d{5}", identifiers.random_receipt_id(rng))
    assert 1 <= int(identifiers.random_branch(rng)) <= 120
    assert 1 <= int(identifiers.random_checkout(rng)) <= 20
    assert re.fullmatch(r"\d{4}", identifiers.random_card_last4(rng))


def test_same_seed_same_values() -> None:
    first = [
        getattr(identifiers, name)(random.Random(42))
        for name in (
            "random_date",
            "random_telephone",
            "random_product_code",
            "random_barcode",
            "random_receipt_id",
        )
    ]
    second = [
        getattr(identifiers, name)(random.Random(42))
        for name in (
            "random_date",
            "random_telephone",
            "random_product_code",
            "random_barcode",
            "random_receipt_id",
        )
    ]
    assert first == second


def test_different_seeds_produce_different_values() -> None:
    assert identifiers.random_barcode(random.Random(1)) != identifiers.random_barcode(
        random.Random(2)
    )


def test_barcode_is_numeric_string() -> None:
    value = identifiers.random_barcode(random.Random(7))
    assert isinstance(value, str)
    assert value.isdigit()


def test_negative_seed_is_accepted() -> None:
    # random.Random handles negative seeds; nothing should crash.
    assert identifiers.random_date(random.Random(-5))
