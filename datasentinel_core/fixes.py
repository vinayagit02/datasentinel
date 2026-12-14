from datasentinel_core.tools import get_conn, CHECKS

FIXES = {
    "products_missing_category": {
        "explanation": "Fill missing category with 'unknown' so reports don't drop these products.",
        "sql": "UPDATE products SET product_category_name = 'unknown' "
               "WHERE product_category_name IS NULL",
    },
    "delivered_without_date": {
        "explanation": "Don't guess a date. Copy these orders to a quarantine table for review.",
        "sql": "CREATE TABLE IF NOT EXISTS quarantine_orders AS "
               "SELECT * FROM orders WHERE order_status = 'delivered' "
               "AND order_delivered_customer_date IS NULL",
    },
}


def propose_fix(check: str) -> dict:
    """Return the fix SQL and how many rows it affects. Does NOT run it."""
    if check not in FIXES:
        return {"check": check, "fix": None, "note": "No automatic fix; needs human investigation."}
    with get_conn() as conn:
        affected = len(conn.execute(CHECKS[check]["sql"]).fetchall())
    return {"check": check, "affected_rows": affected, **FIXES[check]}


def apply_fix(check: str) -> str:
    """Run the fix only after a human types yes."""
    p = propose_fix(check)
    if not p.get("sql"):
        return p["note"]
    print(f"\nProposed fix for {check} ({p['affected_rows']} rows)")
    print("Why:", p["explanation"])
    print("SQL:", p["sql"])
    if input("Apply this fix? Type yes to confirm: ").strip().lower() != "yes":
        return "Skipped. Nothing changed."
    with get_conn() as conn:  # commits on success, rolls back on error
        conn.execute(p["sql"])
    return "Applied."