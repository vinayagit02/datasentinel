from datasentinel_core.tools import CHECKS, run_check, list_tables


def test_tables_loaded():
    tables = list_tables()
    assert "orders" in str(tables)


def test_every_check_returns_result():
    for name in CHECKS:
        r = run_check(name)
        assert r["check"] == name
        assert r["passed"] == (r["failed_rows"] == 0)


def test_known_findings():
    assert run_check("delivered_without_date")["failed_rows"] == 8
    assert run_check("orders_without_items")["failed_rows"] == 1
    assert run_check("duplicate_review_ids")["passed"]