"""Public generation API and receipt lifecycle."""

from __future__ import annotations

import random
import secrets

from .catalog import Catalog, FontBook
from .config import ReceiptConfig
from .layout import Layout
from .models import GeneratedReceipt
from .noise import apply_noise
from .receipt import Receipt
from .rotation import apply_rotation

_MAX_SEED = 2**32 - 1
_NOISE_SEED_MASK = 0xD3634A3
_ROTATION_SEED_MASK = 0x9E3779B1


class ReceiptGenerator:
    """Generate receipts from one fixed configuration.

    Args:
        config: Visual and content settings. Defaults randomize layout.
        seed: Base seed for calls that omit a seed. Random if omitted.
        catalog: Replacement product/store catalogue.
        fonts: Replacement font palette.
    """

    config: ReceiptConfig
    _catalog: Catalog
    _fonts: FontBook
    _base_seed: int
    _counter: int

    def __init__(
        self,
        config: ReceiptConfig | None = None,
        *,
        seed: int | None = None,
        catalog: Catalog | None = None,
        fonts: FontBook | None = None,
    ) -> None:
        """Store configuration and load bundled catalogues when not provided."""
        self.config = config or ReceiptConfig()
        self._catalog = catalog or Catalog.load(
            self.config.language,
            max_product_name_length=self.config.max_product_name_length,
        )
        self._fonts = fonts or FontBook.load(self.config.language)
        self._base_seed = secrets.randbelow(_MAX_SEED + 1) if seed is None else seed
        self._counter = 0

    def sample_layout(self, seed: int | None = None) -> Layout:
        """Sample one reusable layout without generating a receipt."""
        rng = random.Random(seed if seed is not None else secrets.randbelow(_MAX_SEED + 1))
        return self.config.sample_layout(rng)

    def generate(
        self,
        seed: int | None = None,
        *,
        layout: Layout | None = None,
    ) -> GeneratedReceipt:
        """Generate one receipt.

        Args:
            seed: Use this seed for a reproducible receipt. Omit it to take the
                next seed from the generator's counter.
            layout: Reuse a concrete layout. Omit it to sample a new one.

        Returns:
            The rendered image, its structured data, layout, and seed used.
        """
        if seed is None:
            seed = self._base_seed + self._counter
            self._counter += 1

        rng = random.Random(seed)
        layout = layout or self.config.sample_layout(rng)
        font_path = self._fonts.choose(rng)
        receipt = Receipt(
            self.config,
            self._catalog,
            rng,
            layout=layout,
            font_path=font_path,
            barcode_font_path=self._fonts.barcode_font,
        )
        data = receipt.render()

        noisy = self.config.noise.enabled
        image = receipt.image
        if noisy:
            noise_seed = (
                self.config.noise.seed
                if self.config.noise.seed is not None
                else seed ^ _NOISE_SEED_MASK
            )
            image = apply_noise(image, self.config.noise, seed=noise_seed)

        rotated = self.config.rotation.enabled
        if rotated:
            rotation_seed = (
                self.config.rotation.seed
                if self.config.rotation.seed is not None
                else seed ^ _ROTATION_SEED_MASK
            )
            image = apply_rotation(image, self.config.rotation, seed=rotation_seed)

        return GeneratedReceipt(
            image=image,
            data=data,
            seed=seed,
            layout=layout,
            noisy=noisy,
            rotated=rotated,
        )


def generate_receipt(
    config: ReceiptConfig | None = None,
    *,
    seed: int | None = None,
    layout: Layout | None = None,
    catalog: Catalog | None = None,
    fonts: FontBook | None = None,
) -> GeneratedReceipt:
    """Generate one receipt without creating a long-lived generator."""
    return ReceiptGenerator(
        config,
        seed=seed,
        catalog=catalog,
        fonts=fonts,
    ).generate(layout=layout)
