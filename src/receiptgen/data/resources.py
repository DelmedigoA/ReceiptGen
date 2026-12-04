"""Locate bundled catalogues and fonts inside the installed package."""

from __future__ import annotations

from importlib.resources import files
from pathlib import Path


def resources_root() -> Path:
    """Return the directory containing bundled runtime resources."""
    return Path(str(files("receiptgen"))) / "resources"


def resource_dir(resource: str = "english") -> Path:
    """Return one resource folder below the package resource directory."""
    if resource != "english" and not resource.startswith("english/"):
        raise FileNotFoundError(f"resource directory not found: {resource}")
    directory = resources_root() / resource
    if not directory.is_dir():
        raise FileNotFoundError(f"resource directory not found: {directory}")
    return directory


def font_paths(resource: str = "english") -> tuple[Path, ...]:
    """Return every TrueType font bundled in a resource folder."""
    return tuple(sorted((resource_dir(resource) / "fonts").glob("*.ttf")))


def products_path(resource: str = "english") -> Path:
    """Return a newline-separated product-name catalogue path."""
    return resource_dir(resource) / "products" / "names.txt"


def stores_path(resource: str = "english") -> Path:
    """Return a newline-separated store-name catalogue path."""
    return resource_dir(resource) / "stores" / "names.txt"


def background_path(name: str = "light-wood-tabletop.png") -> Path:
    """Return the approved shared presentation background."""
    path = resources_root() / "backgrounds" / name
    if not path.is_file():
        raise FileNotFoundError(f"background image not found: {path}")
    return path
