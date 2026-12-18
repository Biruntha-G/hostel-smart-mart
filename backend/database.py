import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "hostel_smart_mart.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    conn = get_connection()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                price REAL NOT NULL,
                stock INTEGER NOT NULL DEFAULT 0,
                badge TEXT NOT NULL DEFAULT 'IN STOCK'
            );

            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_name TEXT NOT NULL,
                room_number TEXT NOT NULL,
                phone TEXT NOT NULL,
                total_amount REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'CONFIRMED',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL,
                unit_price REAL NOT NULL,
                FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
                FOREIGN KEY (product_id) REFERENCES products(id)
            );
            """
        )

        existing = conn.execute("SELECT COUNT(*) AS cnt FROM products").fetchone()["cnt"]
        if existing == 0:
            seed_products = [
                ("Masala Instant Noodles (4-Pack)", "Snacks", 80.0, 35, "POPULAR"),
                ("Filtered Drinking Water (20L Refill)", "Essentials", 50.0, 20, "DAILY"),
                ("Cold Brew Coffee Cans (2-Pack)", "Beverages", 120.0, 24, "CHILLED"),
                ("Hostel Study Desk Lamp", "Study Gear", 450.0, 12, "NEW"),
                ("Roasted Trail Mix & Dates", "Snacks", 140.0, 30, "HEALTHY"),
                ("Laundry Detergent Pods (12ct)", "Essentials", 210.0, 18, "CARE"),
            ]
            conn.executemany(
                """
                INSERT INTO products (name, category, price, stock, badge)
                VALUES (?, ?, ?, ?, ?)
                """,
                seed_products,
            )
        conn.commit()
    finally:
        conn.close()