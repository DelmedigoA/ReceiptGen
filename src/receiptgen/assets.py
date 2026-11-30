"""Data catalogues: product names, store names, and the font palette.

The catalogues ship as plain text files. They are cleaned and de-duplicated on
load, because the originals contain repeated entries, stray brackets, and names
too long to fit on a receipt row. Cleaning happens at runtime so the source
data stays untouched and the rules stay testable.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from pathlib import Path

from .resources import font_paths, products_path, stores_path

#: Characters that show up in scraped product names but look wrong on paper.
_BRACKETS = str.maketrans({"`": "׳", "[": " ", "]": " ", "\u00a0": " "})


def _clean(line: str) -> str:
    """Normalise whitespace and obvious scraped artefacts in a catalogue line."""
    return " ".join(line.translate(_BRACKETS).split()).strip(" ,;.-")


def _load_lines(path: Path, *, max_length: int | None = None) -> tuple[str, ...]:
    """Read a newline-separated catalogue, preserving first-seen order."""
    if not path.is_file():
        raise FileNotFoundError(f"catalogue not found: {path}")

    seen: dict[str, None] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = _clean(raw)
        if not line:
            continue
        if max_length is not None and len(line) > max_length:
            continue
        seen.setdefault(line, None)
    return tuple(seen)


@dataclass(frozen=True, slots=True)
class Catalog:
    """Immutable pool of names a receipt can draw from."""

    products: tuple[str, ...]
    stores: tuple[str, ...]

    @classmethod
    def load(
        cls,
        language: str = "hebrew",
        *,
        max_product_name_length: int = 20,
    ) -> Catalog:
        """Load and clean both catalogues for ``language``."""
        catalog = cls(
            products=_load_lines(products_path(language), max_length=max_product_name_length),
            stores=_load_lines(stores_path(language)),
        )
        if not catalog.products:
            raise ValueError(f"no usable product names for language {language!r}")
        if not catalog.stores:
            raise ValueError(f"no usable store names for language {language!r}")
        return catalog

    def sample_products(self, rng: random.Random, count: int) -> list[str]:
        """Pick ``count`` product names, allowing repeats only if the pool is small."""
        if count < 0:
            raise ValueError("count cannot be negative")
        if count == 0:
            return []
        if count <= len(self.products):
            return rng.sample(self.products, count)
        # A tiny catalogue should not prevent generation; repeats are acceptable.
        return [rng.choice(self.products) for _ in range(count)]

    def random_store(self, rng: random.Random) -> str:
        """Pick one store name."""
        return rng.choice(self.stores)


@dataclass(frozen=True, slots=True)
class FontBook:
    """The fonts a receipt may be rendered with."""

    paths: tuple[Path, ...]

    @classmethod
    def load(cls, language: str = "hebrew") -> FontBook:
        """Load every ``.ttf`` bundled for ``language``."""
        paths = font_paths(language)
        if not paths:
            raise FileNotFoundError(f"no TrueType fonts bundled for language {language!r}")
        return cls(paths=paths)

    def choose(self, rng: random.Random) -> Path:
        """Pick one font. Selection is seeded so output stays reproducible."""
        return rng.choice(self.paths)
