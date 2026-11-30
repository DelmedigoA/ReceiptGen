"""Locate bundled fonts and catalogues inside the installed package."""

from __future__ import annotations

from importlib.resources import files
from pathlib import Path


def resources_root() -> Path:
    """Return the directory that contains every language resource folder."""
    return Path(str(files("receiptgen"))) / "resources"


def language_dir(language: str) -> Path:
    """Return the resource directory for ``language``.

    Raises:
        FileNotFoundError: If no directory exists for the language.
    """
    directory = resources_root() / language
    if not directory.is_dir():
        available = sorted(path.name for path in resources_root().iterdir() if path.is_dir())
        raise FileNotFoundError(
            f"no resources for language {language!r}; available: {', '.join(available) or 'none'}"
        )
    return directory


def font_paths(language: str) -> tuple[Path, ...]:
    """Return every TrueType font bundled for ``language`` in name order."""
    return tuple(sorted((language_dir(language) / "fonts").glob("*.ttf")))


def products_path(language: str) -> Path:
    """Return the newline-separated product-name catalogue."""
    return language_dir(language) / "products" / "names.txt"


def stores_path(language: str) -> Path:
    """Return the newline-separated store-name catalogue."""
    return language_dir(language) / "stores" / "names.txt"
