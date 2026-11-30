"""The public generation API.

A :class:`ReceiptGenerator` fixes the look (via :class:`ReceiptConfig`) and the
catalogue. Each call to :meth:`generate` builds a self-consistent set of values
and renders it, returning both the image and the underlying data.

Seeding is explicit. Passing a seed produces byte-identical output on every
machine and every run; omitting it derives a new seed from a per-generator
counter, so a batch does not repeat itself.
"""

from __future__ import annotations

import json
import random
import secrets
from dataclasses import dataclass, replace
from pathlib import Path

from faker import Faker
from PIL import Image

from .assets import Catalog, FontBook
from .canvas import Canvas
from .config import ReceiptConfig
from .degrade import degrade
from .identifiers import (
    random_barcode,
    random_branch,
    random_card_last4,
    random_checkout,
    random_date,
    random_product_code,
    random_receipt_id,
    random_telephone,
)
from .models import LineItem, ReceiptData
from .renderer import Renderer

_MAX_SEED = 2**32 - 1

#: Payment methods and how often they appear.
_PAYMENT_METHODS = ("אשראי", "מזומן", "כרטיס חיוב")
_PAYMENT_WEIGHTS = (0.65, 0.20, 0.15)


@dataclass(frozen=True, slots=True)
class GeneratedReceipt:
    """One rendered receipt and the data that produced it."""

    image: Image.Image
    data: ReceiptData
    seed: int

    def save(self, path: str | Path, *, format: str | None = None) -> Path:
        """Write the image, inferring the format from the suffix by default."""
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)

        chosen = (format or target.suffix.lstrip(".") or "png").upper()
        chosen = {"JPG": "JPEG"}.get(chosen, chosen)
        image = self.image
        if chosen in {"JPEG", "PDF"}:
            # Both formats need RGB; the source is grayscale.
            image = image.convert("RGB")
        image.save(target, format=chosen)
        return target

    def save_metadata(self, path: str | Path) -> Path:
        """Write a JSON sidecar next to ``path`` (same stem, ``.json`` suffix)."""
        target = Path(path).with_suffix(".json")
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = {"seed": self.seed, "image": Path(path).name, **self.data.as_dict()}
        target.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        return target

    def degraded(self) -> GeneratedReceipt:
        """Return a copy with scanner-style distortions applied."""
        # Separate RNG so degradation choices never disturb receipt generation.
        rng = random.Random(self.seed ^ 0xD3634A3)
        return replace(self, image=degrade(self.image, rng))


class ReceiptGenerator:
    """Generate receipts using one fixed configuration."""

    def __init__(
        self,
        config: ReceiptConfig | None = None,
        *,
        seed: int | None = None,
        catalog: Catalog | None = None,
        fonts: FontBook | None = None,
    ) -> None:
        """
        Args:
            config: Visual and content settings. Defaults are sensible.
            seed: Base seed for unseeded calls. Random if omitted.
            catalog: Override the product/store catalogue (useful in tests).
            fonts: Override the font palette (useful in tests).
        """
        self.config = config or ReceiptConfig()
        self._catalog = catalog or Catalog.load(
            self.config.language,
            max_product_name_length=self.config.max_product_name_length,
        )
        self._fonts = fonts or FontBook.load(self.config.language)
        self._base_seed = secrets.randbelow(_MAX_SEED + 1) if seed is None else seed
        self._counter = 0

    def generate(self, seed: int | None = None) -> GeneratedReceipt:
        """Generate one receipt.

        Args:
            seed: Use this seed for a reproducible receipt. Omit it to take the
                next seed from the generator's counter.
        """
        if seed is None:
            seed = self._base_seed + self._counter
            self._counter += 1
        return self._generate(seed)

    # ----------------------------------------------------------------- internals

    def _generate(self, seed: int) -> GeneratedReceipt:
        rng = random.Random(seed)
        data = self._build_data(rng)

        canvas = Canvas(
            width=self.config.width,
            font_path=self._fonts.choose(rng),
            height=max(600, self.config.min_height),
            margin_x=self.config.margin_x,
            margin_top=self.config.margin_top,
            margin_bottom=self.config.margin_bottom,
            line_spacing=self.config.line_spacing,
            direction=self.config.direction,
        )
        Renderer(canvas, self.config).render(data)
        image = canvas.crop(min_height=self.config.min_height)
        return GeneratedReceipt(image=image, data=data, seed=seed)

    def _build_data(self, rng: random.Random) -> ReceiptData:
        item_count = rng.randint(self.config.min_items, self.config.max_items)
        names = self._catalog.sample_products(rng, item_count)
        items = tuple(self._make_item(name, rng) for name in names)

        subtotal = round(sum(item.total for item in items), 2)
        vat = round(subtotal * self.config.vat_rate, 2)
        total = round(subtotal + vat, 2)

        payment_method = rng.choices(_PAYMENT_METHODS, weights=_PAYMENT_WEIGHTS)[0]
        card_last4 = None if payment_method == "מזומן" else random_card_last4(rng)

        fake = _faker(rng)
        address = " ".join(fake.address().split()).replace("(", "").replace(")", "")

        return ReceiptData(
            store=self._catalog.random_store(rng),
            date=random_date(rng),
            receipt_id=random_receipt_id(rng),
            branch=random_branch(rng),
            checkout=random_checkout(rng),
            phone=random_telephone(rng),
            fax=random_telephone(rng),
            address=address,
            email=fake.ascii_company_email(),
            domain=fake.domain_name(),
            items=items,
            subtotal=subtotal,
            vat_rate=self.config.vat_rate,
            vat=vat,
            total=total,
            barcode=random_barcode(rng),
            payment_method=payment_method,
            card_last4=card_last4,
            currency=self.config.currency,
        )

    @staticmethod
    def _make_item(name: str, rng: random.Random) -> LineItem:
        """Build one plausible product row, weighed or by unit."""
        weighed = rng.random() < 0.35
        code = random_product_code(rng)

        if weighed:
            quantity = round(rng.uniform(0.25, 2.5), 3)
            unit_price = round(rng.uniform(8, 45), 2)
        else:
            quantity = float(rng.randint(1, 4))
            unit_price = round(rng.uniform(3, 35), 2)

        return LineItem(
            code=code,
            name=name,
            quantity=quantity,
            unit_price=unit_price,
            total=round(quantity * unit_price, 2),
            weighed=weighed,
        )


def _faker(rng: random.Random) -> Faker:
    """Return a Hebrew Faker instance seeded from ``rng``.

    Seeded per call so Faker's global state cannot affect reproducibility.
    """
    fake = Faker("he_IL")
    fake.seed_instance(rng.getrandbits(32))
    return fake
