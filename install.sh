#!/bin/bash
set -euo pipefail

# macOS: uv installs Python 3.15 and the project dependencies.
uv sync

echo
echo "Done. Generate a clean receipt with:"
echo "  uv run receiptgen"
echo "Or opt into scanner noise with:"
echo "  uv run receiptgen --noise"
