#!/bin/bash
set -euo pipefail

# macOS: uv installs Python 3.15 and the dependencies. Pillow's 3.15 wheels
# include Raqm, which is required for Hebrew right-to-left text.
uv sync

echo
echo "Done. Generate a noisy receipt with:"
echo "  uv run receiptgen"
echo "Or a clean one with:"
echo "  uv run receiptgen --no-noise"
