"""Curated, package-bundled receipt typefaces and glyph validation."""

from __future__ import annotations

import random
import struct
from functools import cache
from pathlib import Path

from .layout import LayoutPreset
from .resources import language_dir

_FONT_FILES = {
    "share-tech-mono": "fast_food/fonts/ShareTechMono-Regular.ttf",
    "till-check-mono": "restaurant/fonts/TillCheckMono-Regular.ttf",
    "till-mono": "fast_food/fonts/TillMono-Regular.ttf",
    "ibm-plex-mono": "fast_food/fonts/IBMPlexMono-Regular.ttf",
    "noto-sans-mono": "fast_food/fonts/NotoSansMono[wdth,wght].ttf",
}
_ENGLISH = (
    "share-tech-mono",
    "till-check-mono",
    "till-mono",
    "ibm-plex-mono",
    "noto-sans-mono",
)
_FAMILIES = {
    LayoutPreset.LEGACY: {"english": _ENGLISH},
    LayoutPreset.CLASSIC: {"english": _ENGLISH},
    LayoutPreset.THERMAL: {"english": _ENGLISH},
    LayoutPreset.FAST_FOOD: {"english": _ENGLISH},
    LayoutPreset.RESTAURANT: {"english": _ENGLISH},
    LayoutPreset.PRODUCE: {"english": _ENGLISH},
    LayoutPreset.INFINITE: {"english": _ENGLISH},
}


def font_choices(preset: LayoutPreset, language: str) -> tuple[str, ...]:
    """List fonts visually approved for a preset and script."""
    try:
        return _FAMILIES[preset][language]
    except KeyError as exc:
        raise ValueError(f"no curated fonts for {preset.value} in {language}") from exc


def select_font(
    preset: LayoutPreset,
    language: str,
    selection: str | None,
    seed: int,
) -> Path | None:
    """Resolve an explicit font or seed-sample ``auto`` without global RNG draws."""
    if selection is None:
        return None
    choices = font_choices(preset, language)
    if selection == "auto":
        name = random.Random(f"{seed}:{preset.value}:font").choice(choices)
    elif selection in choices:
        name = selection
    else:
        raise ValueError(
            f"font {selection!r} is not available for {preset.value} in {language}; "
            f"choose one of: {', '.join((*choices, 'auto'))}"
        )
    path = language_dir(language) / _FONT_FILES[name]
    if not path.is_file():
        raise FileNotFoundError(f"bundled font not found: {path}")
    return path


@cache
def _cmap(path: Path) -> frozenset[int]:
    """Read Unicode character mappings from TrueType cmap format 4/12 tables."""
    raw = path.read_bytes()
    table_count = struct.unpack_from(">H", raw, 4)[0]
    cmap_offset = next(
        struct.unpack_from(">I", raw, 12 + 16 * index + 8)[0]
        for index in range(table_count)
        if raw[12 + 16 * index : 16 + 16 * index] == b"cmap"
    )
    _, count = struct.unpack_from(">HH", raw, cmap_offset)
    subtables = []
    for index in range(count):
        platform, encoding, offset = struct.unpack_from(">HHI", raw, cmap_offset + 4 + index * 8)
        if platform == 0 or (platform == 3 and encoding in (1, 10)):
            subtable = cmap_offset + offset
            fmt = struct.unpack_from(">H", raw, subtable)[0]
            subtables.append((fmt, subtable))
    result: set[int] = set()
    for fmt, offset in subtables:
        if fmt == 12:
            groups = struct.unpack_from(">I", raw, offset + 12)[0]
            for index in range(groups):
                start, end, glyph = struct.unpack_from(">III", raw, offset + 16 + index * 12)
                if glyph:
                    result.update(range(start, end + 1))
        elif fmt == 4:
            length = struct.unpack_from(">H", raw, offset + 2)[0]
            segments = struct.unpack_from(">H", raw, offset + 6)[0] // 2
            end_start = offset + 14
            start_start = end_start + segments * 2 + 2
            delta_start = start_start + segments * 2
            range_start = delta_start + segments * 2
            for index in range(segments):
                end = struct.unpack_from(">H", raw, end_start + index * 2)[0]
                start = struct.unpack_from(">H", raw, start_start + index * 2)[0]
                delta = struct.unpack_from(">h", raw, delta_start + index * 2)[0]
                range_offset = struct.unpack_from(">H", raw, range_start + index * 2)[0]
                for codepoint in range(start, min(end, 0xFFFF) + 1):
                    if codepoint == 0xFFFF:
                        continue
                    if range_offset == 0:
                        glyph = (codepoint + delta) & 0xFFFF
                    else:
                        glyph_position = (
                            range_start + index * 2 + range_offset + 2 * (codepoint - start)
                        )
                        if glyph_position + 2 > offset + length:
                            continue
                        glyph = struct.unpack_from(">H", raw, glyph_position)[0]
                        if glyph:
                            glyph = (glyph + delta) & 0xFFFF
                    if glyph:
                        result.add(codepoint)
    return frozenset(result)


def missing_glyphs(path: Path, text: str) -> tuple[str, ...]:
    """Return distinct printable characters not supported by a bundled font."""
    covered = _cmap(path)
    return tuple(
        dict.fromkeys(char for char in text if char.isprintable() and ord(char) not in covered)
    )


def require_glyph_coverage(path: Path, text: str) -> None:
    """Raise a useful error instead of allowing Pillow's missing-glyph box."""
    missing = missing_glyphs(path, text)
    if missing:
        sample = " ".join(f"U+{ord(char):04X} {char!r}" for char in missing[:8])
        raise ValueError(f"font {path.name!r} lacks glyph coverage for: {sample}")


def text_from_values(value: object) -> str:
    """Collect textual values recursively from receipt metadata models."""
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return " ".join(text_from_values(item) for item in value.values())
    if isinstance(value, (list, tuple)):
        return " ".join(text_from_values(item) for item in value)
    return ""
