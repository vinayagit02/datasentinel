from fastapi.testclient import TestClient
from api import app
from datasentinel_core.tools import CHECKS

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_checks_endpoint():
    r = client.get("/checks")
    assert r.status_code == 200
    assert len(r.json()) == len(CHECKS)


def test_unknown_check_fix_is_404():
    assert client.get("/checks/not_a_check/fix").status_code == 404


def test_no_apply_endpoint():
    # Safety: the API must never apply fixes.
    paths = [route.path for route in app.routes]
    assert not any("apply" in p for p in paths)