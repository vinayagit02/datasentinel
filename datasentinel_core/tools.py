import os
import sqlite3
from pathlib import Path

DEFAULT_DB = Path(__file__).resolve().parent.parent / "data" / "olist.db"
DB_PATH = Path(os.getenv("DATASENTINEL_DB", DEFAULT_DB))


def get_conn(readonly: bool = False):
    """readonly=True: the database itself refuses any write."""
    if readonly:
        uri = Path(DB_PATH).resolve().as_uri() + "?mode=ro"
        return sqlite3.connect(uri, uri=True)
    return sqlite3.connect(DB_PATH)


def list_tables() -> list[str]:
    """Return all table names in the database."""
    with get_conn(readonly=True) as conn:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
    return [r[0] for r in rows]


def profile_table(table: str) -> dict:
    """Profile each column: nulls, distinct values, min, max."""
    if table not in list_tables():  # guardrail: only real tables
        raise ValueError(f"Unknown table: {table}")

    with get_conn(readonly=True) as conn:
        total = conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
        cols = [r[1] for r in conn.execute(f'PRAGMA table_info("{table}")')]

        columns = {}
        for c in cols:
            nulls, distinct, mn, mx = conn.execute(
                f'SELECT SUM("{c}" IS NULL), COUNT(DISTINCT "{c}"), '
                f'MIN("{c}"), MAX("{c}") FROM "{table}"'
            ).fetchone()
            columns[c] = {
                "null_count": nulls,
                "null_pct": round(100 * nulls / total, 2) if total else 0,
                "distinct": distinct,
                "min": mn,
                "max": mx,
            }

    return {"table": table, "row_count": total, "columns": columns}

CHECKS = {
    "delivered_without_date": {
        "description": "Orders marked delivered but missing a delivery date",
        "sql": """SELECT order_id FROM orders
                  WHERE order_status = 'delivered'
                  AND order_delivered_customer_date IS NULL""",
    },
    "delivered_before_purchase": {
        "description": "Delivery date earlier than purchase date",
        "sql": """SELECT order_id FROM orders
                  WHERE order_delivered_customer_date < order_purchase_timestamp""",
    },
    "orphan_order_items": {
        "description": "Order items pointing to an order that doesn't exist",
        "sql": """SELECT oi.order_id FROM order_items oi
                  LEFT JOIN orders o ON oi.order_id = o.order_id
                  WHERE o.order_id IS NULL""",
    },
    "negative_price": {
        "description": "Order items with price <= 0",
        "sql": "SELECT order_id, price FROM order_items WHERE price <= 0",
    },
    "review_score_out_of_range": {
        "description": "Review scores outside 1-5",
        "sql": """SELECT review_id, review_score FROM order_reviews
                  WHERE review_score NOT BETWEEN 1 AND 5""",
    },
}


def run_check(name: str, sample_size: int = 5) -> dict:
    """Run a named check. Returns failing row count and a few examples."""
    if name not in CHECKS:
        raise ValueError(f"Unknown check: {name}")
    check = CHECKS[name]
    with get_conn(readonly=True) as conn:
        rows = conn.execute(check["sql"]).fetchall()
    return {
        "check": name,
        "description": check["description"],
        "failed_rows": len(rows),
        "passed": len(rows) == 0,
        "sample": rows[:sample_size],
    }

CHECKS.update({
    "orders_without_items": {
        "description": "Delivered or shipped orders that have no order_items rows",
        "sql": """SELECT o.order_id, o.order_status FROM orders o
                  LEFT JOIN order_items oi ON o.order_id = oi.order_id
                  WHERE oi.order_id IS NULL
                  AND o.order_status IN ('delivered', 'shipped')""",
    },
    "orders_missing_customer": {
        "description": "Orders whose customer_id is not in customers",
        "sql": """SELECT o.order_id FROM orders o
                  LEFT JOIN customers c ON o.customer_id = c.customer_id
                  WHERE c.customer_id IS NULL""",
    },
    "approved_before_purchase": {
        "description": "Order approved before it was purchased",
        "sql": """SELECT order_id FROM orders
                  WHERE order_approved_at < order_purchase_timestamp""",
    },
    "negative_payment": {
        "description": "Payments with value < 0",
        "sql": "SELECT order_id, payment_value FROM order_payments WHERE payment_value < 0",
    },
    "duplicate_review_ids": {
        "description": "Same review_id on the same order more than once",
        "sql": """SELECT review_id, order_id, COUNT(*) AS n FROM order_reviews
                  GROUP BY review_id, order_id HAVING COUNT(*) > 1""",
    },
    "products_missing_category": {
        "description": "Products with no category name",
        "sql": "SELECT product_id FROM products WHERE product_category_name IS NULL",
    },
})