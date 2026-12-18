from typing import List, Optional
from pydantic import BaseModel, Field


class ProductOut(BaseModel):
    id: int
    name: str
    category: str
    price: float
    stock: int
    badge: str


class ProductCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    category: str = Field(..., min_length=2, max_length=60)
    price: float = Field(..., gt=0)
    stock: int = Field(..., ge=0)
    badge: str = Field(default="IN STOCK", max_length=24)


class OrderItemIn(BaseModel):
    product_id: int
    quantity: int = Field(..., gt=0)


class OrderCreate(BaseModel):
    student_name: str = Field(..., min_length=2, max_length=100)
    room_number: str = Field(..., min_length=1, max_length=30)
    phone: str = Field(..., min_length=6, max_length=25)
    items: List[OrderItemIn] = Field(..., min_length=1)


class OrderItemOut(BaseModel):
    product_id: int
    product_name: str
    quantity: int
    unit_price: float


class OrderOut(BaseModel):
    id: int
    student_name: str
    room_number: str
    phone: str
    total_amount: float
    status: str
    created_at: str
    items: List[OrderItemOut] = []


class StorefrontMetaOut(BaseModel):
    brand_name: str
    tagline_script: str
    hero_title: str
    hero_pill: str
    subtitle: str
    cta_pill: str
    seal_script: str
    seal_sub: str
    whatsapp_number: str
    address: str
    highlights: List[dict]
    total_products: int
    total_orders: int
    low_stock_count: Optional[int] = 0