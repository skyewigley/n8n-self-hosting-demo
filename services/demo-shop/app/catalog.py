"""A fake product catalog.

Every product is generated from its id, so the shop needs no database and
always serves the same products. Prices and stock are seeded with the current
time bucket as well, so they change every few minutes.
"""

import random
from dataclasses import dataclass
from datetime import datetime

CATEGORIES = {
    "Headphones": (29, 349),
    "Keyboards": (39, 229),
    "Monitors": (129, 899),
    "Webcams": (24, 199),
    "Microphones": (49, 399),
    "Desk Lamps": (19, 149),
}

BRANDS = ["Arlo", "Brightline", "Corvo", "Dune", "Elmwood", "Fennic", "Graft", "Halden"]
MODELS = ["One", "Pro", "Air", "Max", "Lite", "Studio", "Go", "Plus"]

PRICE_CHANGE_CHANCE = 0.3
OUT_OF_STOCK_CHANCE = 0.1


@dataclass(frozen=True)
class Product:
    id: int
    name: str
    category: str
    price: float
    in_stock: bool


class Catalog:
    def __init__(self, size: int, price_change_minutes: int):
        self.size = size
        self.price_change_minutes = price_change_minutes

    def get(self, product_id: int, now: datetime) -> Product | None:
        if not 1 <= product_id <= self.size:
            return None

        stable = random.Random(product_id)
        category = stable.choice(list(CATEGORIES))
        name = f"{stable.choice(BRANDS)} {category[:-1]} {stable.choice(MODELS)} {stable.randint(1, 9)}"
        low, high = CATEGORIES[category]
        base_price = stable.uniform(low, high)

        current = random.Random(f"{product_id}:{self._bucket(now)}")
        price = base_price
        if current.random() < PRICE_CHANGE_CHANCE:
            price *= current.uniform(0.8, 1.2)

        return Product(
            id=product_id,
            name=name,
            category=category,
            price=max(round(price), 1) - 0.01,
            in_stock=current.random() >= OUT_OF_STOCK_CHANCE,
        )

    def page(self, page: int, per_page: int, now: datetime) -> list[Product]:
        first = (page - 1) * per_page + 1
        last = min(first + per_page - 1, self.size)
        return [self.get(product_id, now) for product_id in range(first, last + 1)]

    def _bucket(self, now: datetime) -> int:
        return int(now.timestamp() // (self.price_change_minutes * 60))
