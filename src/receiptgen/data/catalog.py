"""Product, store, and font catalogues used to compose receipts."""

from __future__ import annotations

import random
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from .resources import font_paths, products_path, stores_path


def _load_lines(
    path: Path, *, max_length: int | None = None, enriched: bool = False
) -> tuple[str, ...]:
    """Read a newline-separated catalogue, cleaning and de-duplicating lines."""
    paths = (path, path.with_name("additional.txt")) if enriched else (path,)
    names: dict[str, None] = {}
    for source in paths:
        if not source.is_file():
            raise FileNotFoundError(f"catalogue not found: {source}")
        for raw_line in source.read_text(encoding="utf-8").splitlines():
            name = raw_line.strip().replace("  ", " ")
            if not name or (max_length is not None and len(name) >= max_length):
                continue
            names.setdefault(name, None)
    return tuple(names)


@dataclass(frozen=True, slots=True)
class Catalog:
    """Immutable pool of product and store names.

    Construction is direct, so callers can supply their own names without
    loading files. :meth:`load` reads the bundled catalogues.
    """

    products: tuple[str, ...]
    stores: tuple[str, ...]

    def __post_init__(self) -> None:
        """Reject empty catalogues early; sampling would fail later."""
        if not self.products:
            raise ValueError("catalog needs at least one product name")
        if not self.stores:
            raise ValueError("catalog needs at least one store name")

    @classmethod
    def load(
        cls,
        resource: str = "english",
        *,
        max_product_name_length: int = 20,
        enriched: bool = False,
    ) -> Self:
        """Load bundled names, including supplemental lists if ``enriched`` is set."""
        return cls(
            products=_load_lines(
                products_path(resource),
                max_length=max_product_name_length,
                enriched=enriched,
            ),
            stores=_load_lines(stores_path(resource), enriched=enriched),
        )

    def sample_products(self, rng: random.Random, count: int) -> list[str]:
        """Pick ``count`` names with replacement, then shuffle them."""
        if count < 0:
            raise ValueError("count cannot be negative")
        names = rng.choices(self.products, k=count)
        rng.shuffle(names)
        return names

    def random_store(self, rng: random.Random) -> str:
        """Pick one store name."""
        return rng.choice(self.stores)


@dataclass(frozen=True, slots=True)
class FontBook:
    """The TrueType fonts a receipt may be rendered with."""

    paths: tuple[Path, ...]

    def __post_init__(self) -> None:
        """Reject an empty font set early."""
        if not self.paths:
            raise ValueError("font book needs at least one font path")

    @classmethod
    def load(cls, resource: str = "english") -> Self:
        """Load every bundled TrueType font in one resource folder."""
        paths = font_paths(resource)
        if not paths:
            raise FileNotFoundError(f"no TrueType fonts bundled in resource {resource!r}")
        return cls(paths=paths)

    def choose(self, rng: random.Random) -> Path:
        """Pick one font using the seeded generator."""
        return rng.choice(self.paths)

    @property
    def barcode_font(self) -> Path:
        """Font used for the human-readable text under the barcode."""
        return next((path for path in self.paths if path.name == "cour.ttf"), self.paths[0])
