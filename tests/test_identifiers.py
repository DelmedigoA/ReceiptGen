"""Formats and determinism of generated identifiers."""

from __future__ import annotations

import random
import re
import string

from receiptgen.data.identifiers import (
    random_barcode,
    random_branch,
    random_checkout,
    random_date,
    random_product_code,
    random_receipt_id,
    random_telephone,
)

_ALPHABET = set(string.digits + string.ascii_uppercase + "-")


def test_telephone_has_an_israeli_area_code_and_seven_digits() -> None:
    """Telephone values keep the original ``NN-NNNNNNN`` shape."""
    assert re.fullmatch(r"0[2-9]-\d{7}", random_telephone(random.Random(4)))


def test_date_stays_in_the_original_window_and_format() -> None:
    """Dates use day/month/year without zero padding."""
    value = random_date(random.Random(4))
    match = re.fullmatch(r"(\d{1,2})([/-])(\d{1,2})\2(2023|2024)", value)

    assert match is not None
    assert 1 <= int(match.group(1)) <= 28
    assert 1 <= int(match.group(3)) <= 12


def test_product_code_is_thirteen_digits_starting_with_seven() -> None:
    """Product codes keep the Israeli catalogue prefix and length."""
    code = random_product_code(random.Random(4))

    assert len(code) == 13
    assert code.startswith("7")
    assert code.isdigit()


def test_barcode_is_code39_compatible() -> None:
    """Barcode values are either 18 characters or 16 digits."""
    for seed in range(20):
        value = random_barcode(random.Random(seed))
        assert len(value) in {16, 18}
        assert set(value) <= _ALPHABET


def test_receipt_branch_and_checkout_ranges() -> None:
    """Metadata values stay inside the ranges the original layout printed."""
    rng = random.Random(4)

    assert re.fullmatch(r"\d{5}", random_receipt_id(rng))
    assert 0 <= int(random_branch(rng)) <= 1000
    assert 0 <= int(random_checkout(rng)) <= 30


def test_identifiers_are_seeded() -> None:
    """Identical seeds produce identical identifiers."""
    first = [random_telephone(random.Random(9)), random_date(random.Random(9))]
    second = [random_telephone(random.Random(9)), random_date(random.Random(9))]

    assert first == second
