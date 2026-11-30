"""Seeded generators for the identifiers printed on a receipt."""

from __future__ import annotations

import random
import string
from typing import Final

_AREA_CODES: Final[tuple[str, ...]] = ("02", "03", "04", "05", "06", "07", "08", "09")
_BARCODE_ALPHABET: Final[str] = string.digits + string.ascii_uppercase + "-"
_PAYMENT_METHODS: Final[tuple[str, ...]] = ("VISA", "MASTERCARD", "AMEX", "DEBIT", "CASH")


def random_telephone(rng: random.Random) -> str:
    """Return a landline number such as ``03-6543210``.

    The original implementation consumed one extra random draw for a separator
    that was never used. That draw is kept so seeded output stays stable.
    """
    area_code = rng.choice(_AREA_CODES)
    number = rng.randint(1_000_000, 9_999_999)
    rng.random()
    return f"{area_code}-{number}"


def random_date(rng: random.Random) -> str:
    """Return a date formatted ``D/M/YYYY`` or ``D-M-YYYY``."""
    year = rng.randint(2023, 2024)
    month = rng.randint(1, 12)
    day = rng.randint(1, 28)
    separator = "/" if rng.random() > 0.5 else "-"
    return f"{day}{separator}{month}{separator}{year}"


def random_product_code(rng: random.Random) -> str:
    """Return a 13-digit product code starting with 7."""
    return f"7{rng.randint(10**11, 10**12 - 1)}"


def random_barcode(rng: random.Random) -> str:
    """Return a 16-18 character Code39-compatible barcode value."""
    if rng.random() > 0.5:
        return "".join(rng.choices(_BARCODE_ALPHABET, k=18))
    return str(rng.randint(10**15, 10**16 - 1))


def random_receipt_id(rng: random.Random) -> str:
    """Return a five-digit receipt number."""
    return str(rng.randint(10_000, 99_999))


def random_branch(rng: random.Random) -> str:
    """Return a branch number in the range printed by the original layout."""
    return str(rng.randint(0, 1000))


def random_checkout(rng: random.Random) -> str:
    """Return a checkout-lane number in the range printed by the original layout."""
    return str(rng.randint(0, 30))


def random_us_date(rng: random.Random) -> str:
    """Return a US-style date formatted ``MM/DD/YYYY``."""
    year = rng.randint(2023, 2025)
    month = rng.randint(1, 12)
    day = rng.randint(1, 28)
    return f"{month:02d}/{day:02d}/{year}"


def random_us_phone(rng: random.Random) -> str:
    """Return a US-style phone number such as ``(512) 555-0142``."""
    area = rng.randint(200, 999)
    exchange = rng.randint(200, 999)
    line = rng.randint(1000, 9999)
    return f"({area}) {exchange}-{line}"


def random_time(rng: random.Random) -> str:
    """Return a plausible shopping time formatted ``HH:MM``."""
    return f"{rng.randint(7, 21):02d}:{rng.randint(0, 59):02d}"


def random_payment_method(rng: random.Random) -> str:
    """Return a common card or cash tender label."""
    return rng.choice(_PAYMENT_METHODS)
