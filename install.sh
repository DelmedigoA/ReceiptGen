#!/bin/bash
set -euo pipefail

# macOS: uv installs Python 3.15 and the dependencies. Pillow's 3.15 wheels
# include Raqm, which is required for Hebrew right-to-left text.
uv sync

echo
echo "Done. Generate a receipt with:"
echo "  uv run python generate.py"
echo "Then open it with:"
echo "  open receipt.png"
