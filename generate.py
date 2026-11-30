"""Compatibility entry point for the original ``python generate.py`` command."""

from __future__ import annotations

from receiptgen.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
