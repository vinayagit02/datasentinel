import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "olist.db"


def get_conn():
    return sqlite3.connect(DB_PATH)


def list_tables() -> list[str]:
    """Return all table names in the database."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
    return [r[0] for r in rows]


def profile_table(table: str) -> dict:
    """Profile each column: nulls, distinct values, min, max."""
    if table not in list_tables():  # guardrail: only real tables
        raise ValueError(f"Unknown table: {table}")

    with get_conn() as conn:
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
    with get_conn() as conn:
        rows = conn.execute(check["sql"]).fetchall()
    return {
        "check": name,
        "description": check["description"],
        "failed_rows": len(rows),
        "passed": len(rows) == 0,
        "sample": rows[:sample_size],
    }