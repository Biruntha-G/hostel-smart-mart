from dataclasses import dataclass


@dataclass
class ProductRecord:
    id: int
    name: str
    category: str
    price: float
    stock: int
    badge: str