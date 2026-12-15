"""Copy olist.db to eval.db and plant known errors. Writes a manifest of what was planted."""
import json, random, shutil, sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "olist.db"
DST = ROOT / "data" / "eval.db"
MANIFEST = ROOT / "eval" / "manifest.json"
random.seed(42)  # same errors every run, so results are repeatable


def pick(conn, sql, n):
    ids = [r[0] for r in conn.execute(sql)]
    return random.sample(ids, n)


def main():
    shutil.copy(SRC, DST)
    conn = sqlite3.connect(DST)
    planted = {}

    # 1. Delivered orders lose their delivery date
    ids = pick(conn, "SELECT order_id FROM orders WHERE order_status='delivered' "
                     "AND order_delivered_customer_date IS NOT NULL", 40)
    nulls, before = ids[:20], ids[20:]
    conn.executemany("UPDATE orders SET order_delivered_customer_date=NULL WHERE order_id=?",
                     [(i,) for i in nulls])
    planted["delivered_without_date"] = 20

    # 2. Delivery date set before purchase (different orders)
    conn.executemany("UPDATE orders SET order_delivered_customer_date="
                     "datetime(order_purchase_timestamp, '-3 days') WHERE order_id=?",
                     [(i,) for i in before])
    planted["delivered_before_purchase"] = 20

    # 3. Negative item prices
    rows = pick(conn, "SELECT rowid FROM order_items", 15)
    conn.executemany("UPDATE order_items SET price=-price WHERE rowid=?", [(r,) for r in rows])
    planted["negative_price"] = 15

    # 4. Review scores out of range
    rows = pick(conn, "SELECT rowid FROM order_reviews", 10)
    conn.executemany("UPDATE order_reviews SET review_score=7 WHERE rowid=?", [(r,) for r in rows])
    planted["review_score_out_of_range"] = 10

    # 5. Negative payments
    rows = pick(conn, "SELECT rowid FROM order_payments WHERE payment_value > 0", 10)
    conn.executemany("UPDATE order_payments SET payment_value=-payment_value WHERE rowid=?",
                     [(r,) for r in rows])
    planted["negative_payment"] = 10

    # 6. Products lose their category
    rows = pick(conn, "SELECT rowid FROM products", 25)
    conn.executemany("UPDATE products SET product_category_name=NULL WHERE rowid=?",
                     [(r,) for r in rows])
    planted["products_missing_category"] = 25

    conn.commit()
    conn.close()
    MANIFEST.write_text(json.dumps(planted, indent=2))
    print(f"Created {DST.name} with planted errors:")
    for k, v in planted.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()