"""Locate bundled assets inside an installed package.

Resources are shipped as package data (see ``pyproject.toml``), so paths are
resolved through :mod:`importlib.resources` rather than relative to the
current working directory. That is what makes the project work the same from
a checkout, an editable install, and a wheel.
"""

from __future__ import annotations

from importlib.resources import files
from pathlib import Path


def resources_root() -> Path:
    """Return the directory that holds every language resource folder."""
    return Path(str(files("receiptgen"))) / "resources"


def language_dir(language: str) -> Path:
    """Return the resource folder for ``language``, failing loudly if absent."""
    directory = resources_root() / language
    if not directory.is_dir():
        available = sorted(p.name for p in resources_root().iterdir() if p.is_dir())
        raise FileNotFoundError(
            f"no resources for language {language!r}; available: {', '.join(available) or 'none'}"
        )
    return directory


def font_paths(language: str) -> tuple[Path, ...]:
    """Return every TrueType font available for ``language``."""
    return tuple(sorted((language_dir(language) / "fonts").glob("*.ttf")))


def products_path(language: str) -> Path:
    """Return the newline-separated product-name catalogue."""
    return language_dir(language) / "products" / "names.txt"


def stores_path(language: str) -> Path:
    """Return the newline-separated store-name catalogue."""
    return language_dir(language) / "stores" / "names.txt"
