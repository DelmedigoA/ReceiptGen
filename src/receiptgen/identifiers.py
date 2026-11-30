"""Small, seeded generators for the identifiers printed on a receipt.

Every function takes an explicit :class:`random.Random`, so generation is
reproducible and no global random state leaks between receipts. Formats only
describe what a plausible Israeli receipt prints; none of the values are real.
"""

from __future__ import annotations

import random

#: Area codes used for landlines in Israel.
_AREA_CODES = ("02", "03", "04", "05", "06", "07", "08", "09")

#: Receipts are dated within this window rather than "today", so a given seed
#: produces the same receipt forever.
_FIRST_YEAR = 2024
_LAST_YEAR = 2026


def random_date(rng: random.Random) -> str:
    """Return a date formatted ``DD/MM/YYYY``."""
    day = rng.randint(1, 28)
    month = rng.randint(1, 12)
    year = rng.randint(_FIRST_YEAR, _LAST_YEAR)
    return f"{day:02d}/{month:02d}/{year}"


def random_telephone(rng: random.Random) -> str:
    """Return a landline number such as ``03-6543210``."""
    return f"{rng.choice(_AREA_CODES)}-{rng.randint(1_000_000, 9_999_999)}"


def random_product_code(rng: random.Random) -> str:
    """Return a 13-digit product code starting with 7, as Israeli catalogues do."""
    return f"7{rng.randint(100_000_000_000, 999_999_999_999):012d}"


def random_barcode(rng: random.Random) -> str:
    """Return 16 digits suitable for a Code39 barcode."""
    return f"{rng.randrange(10**15, 10**16):016d}"


def random_receipt_id(rng: random.Random) -> str:
    """Return a five-digit receipt number."""
    return f"{rng.randint(10_000, 99_999)}"


def random_branch(rng: random.Random) -> str:
    """Return a branch number."""
    return str(rng.randint(1, 120))


def random_checkout(rng: random.Random) -> str:
    """Return a checkout-lane number."""
    return str(rng.randint(1, 20))


def random_card_last4(rng: random.Random) -> str:
    """Return four digits used as a masked card suffix."""
    return f"{rng.randint(0, 9_999):04d}"
