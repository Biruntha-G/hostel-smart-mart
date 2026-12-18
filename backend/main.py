from contextlib import asynccontextmanager
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.database import get_connection, init_db
from backend.schemas import (
    OrderCreate,
    OrderItemOut,
    OrderOut,
    ProductCreate,
    ProductOut,
    StorefrontMetaOut,
)

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Hostel Smart Mart API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
def serve_index():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/api/meta", response_model=StorefrontMetaOut)
def get_meta():
    conn = get_connection()
    try:
        total_products = conn.execute("SELECT COUNT(*) AS c FROM products").fetchone()["c"]
        total_orders = conn.execute("SELECT COUNT(*) AS c FROM orders").fetchone()["c"]
        low_stock = conn.execute("SELECT COUNT(*) AS c FROM products WHERE stock <= 10").fetchone()["c"]
    finally:
        conn.close()

    return StorefrontMetaOut(
        brand_name="HOSTEL SMART MART",
        tagline_script="More Than Just a",
        hero_title="SMART MART",
        hero_pill="IT'S YOUR ROOM ESSENTIALS",
        subtitle="Safe, Fast & Student-Friendly\nDaily Needs for Every Resident.",
        cta_pill="Shop. Save. Study.",
        seal_script="Your Comfort,",
        seal_sub="OUR PRIORITY",
        whatsapp_number="0349 5324352",
        address="House No: 1451, Street 33 G-11/2, Hostel Block",
        highlights=[
            {"label": "Safe & Sealed", "icon": "shield"},
            {"label": "Fast Delivery", "icon": "wifi"},
            {"label": "Room Restock", "icon": "sofa"},
            {"label": "Fresh Snacks", "icon": "bowl"},
            {"label": "Study Gear", "icon": "book"},
        ],
        total_products=total_products,
        total_orders=total_orders,
        low_stock_count=low_stock,
    )


@app.get("/api/products", response_model=List[ProductOut])
def list_products(category: Optional[str] = Query(default=None)):
    conn = get_connection()
    try:
        if category and category != "All":
            rows = conn.execute(
                "SELECT id, name, category, price, stock, badge FROM products WHERE category = ? ORDER BY id ASC",
                (category,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, name, category, price, stock, badge FROM products ORDER BY id ASC"
            ).fetchall()
        return [ProductOut(**dict(r)) for r in rows]
    finally:
        conn.close()


@app.post("/api/products", response_model=ProductOut, status_code=201)
def create_product(payload: ProductCreate):
    conn = get_connection()
    try:
        cur = conn.execute(
            """
            INSERT INTO products (name, category, price, stock, badge)
            VALUES (?, ?, ?, ?, ?)
            """,
            (payload.name, payload.category, payload.price, payload.stock, payload.badge.upper()),
        )
        conn.commit()
        row = conn.execute(
            "SELECT id, name, category, price, stock, badge FROM products WHERE id = ?",
            (cur.lastrowid,),
        ).fetchone()
        return ProductOut(**dict(row))
    finally:
        conn.close()


@app.post("/api/orders", response_model=OrderOut, status_code=201)
def create_order(payload: OrderCreate):
    conn = get_connection()
    try:
        total_amount = 0.0
        resolved_items = []

        for item in payload.items:
            prod = conn.execute(
                "SELECT id, name, price, stock FROM products WHERE id = ?",
                (item.product_id,),
            ).fetchone()
            if not prod:
                raise HTTPException(status_code=404, detail=f"Product {item.product_id} not found.")
            if prod["stock"] < item.quantity:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient stock for {prod['name']} (available: {prod['stock']}).",
                )
            line_total = float(prod["price"]) * item.quantity
            total_amount += line_total
            resolved_items.append((prod["id"], prod["name"], item.quantity, float(prod["price"])))

        cur = conn.execute(
            """
            INSERT INTO orders (student_name, room_number, phone, total_amount, status)
            VALUES (?, ?, ?, ?, 'CONFIRMED')
            """,
            (payload.student_name, payload.room_number, payload.phone, round(total_amount, 2)),
        )
        order_id = cur.lastrowid

        for prod_id, _, qty, unit_price in resolved_items:
            conn.execute(
                """
                INSERT INTO order_items (order_id, product_id, quantity, unit_price)
                VALUES (?, ?, ?, ?)
                """,
                (order_id, prod_id, qty, unit_price),
            )
            conn.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ?",
                (qty, prod_id),
            )

        conn.commit()

        order_row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        item_rows = conn.execute(
            """
            SELECT oi.product_id, p.name AS product_name, oi.quantity, oi.unit_price
            FROM order_items oi
            JOIN products p ON p.id = oi.product_id
            WHERE oi.order_id = ?
            """,
            (order_id,),
        ).fetchall()

        return OrderOut(
            id=order_row["id"],
            student_name=order_row["student_name"],
            room_number=order_row["room_number"],
            phone=order_row["phone"],
            total_amount=order_row["total_amount"],
            status=order_row["status"],
            created_at=order_row["created_at"],
            items=[OrderItemOut(**dict(r)) for r in item_rows],
        )
    finally:
        conn.close()


@app.get("/api/orders", response_model=List[OrderOut])
def list_orders():
    conn = get_connection()
    try:
        orders = conn.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 25").fetchall()
        result: List[OrderOut] = []
        for o in orders:
            items = conn.execute(
                """
                SELECT oi.product_id, p.name AS product_name, oi.quantity, oi.unit_price
                FROM order_items oi
                JOIN products p ON p.id = oi.product_id
                WHERE oi.order_id = ?
                """,
                (o["id"],),
            ).fetchall()
            result.append(
                OrderOut(
                    id=o["id"],
                    student_name=o["student_name"],
                    room_number=o["room_number"],
                    phone=o["phone"],
                    total_amount=o["total_amount"],
                    status=o["status"],
                    created_at=o["created_at"],
                    items=[OrderItemOut(**dict(i)) for i in items],
                )
            )
        return result
    finally:
        conn.close()