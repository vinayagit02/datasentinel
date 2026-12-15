import sqlite3
import pytest
from datasentinel_core.tools import get_conn
from api import app


def test_readonly_connection_blocks_writes():
    with pytest.raises(sqlite3.OperationalError):
        with get_conn(readonly=True) as conn:
            conn.execute("DELETE FROM orders")


def test_readonly_connection_can_read():
    with get_conn(readonly=True) as conn:
        assert conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0] > 0


def test_api_has_no_write_methods_except_ask():
    # Only POST /ask is allowed; no PUT, PATCH, DELETE anywhere.
    for route in app.routes:
        methods = getattr(route, "methods", set()) or set()
        assert not methods & {"PUT", "PATCH", "DELETE"}
        if "POST" in methods:
            assert route.path == "/ask"