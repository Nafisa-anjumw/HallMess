import pytest
from datetime import datetime
from fastapi.testclient import TestClient
from unittest.mock import Mock
from app.main import create_app

@pytest.fixture
def api():
    sms = Mock()
    c = TestClient(create_app(sms_sender=sms, clock=lambda: datetime(2026, 11, 1, 8, 0)))
    c.sms = sms
    return c

def member(api, name="Rafi", phone="01712345678"):
    return api.post("/members", json={"name": name, "room": "B-1", "phone": phone})

def test_full_month_flow(api):
    a = member(api).json()["id"]; b = member(api, "Tania", "01812345678").json()["id"]
    api.post("/meals/off", json={"member_id": b, "day": "2026-11-10", "slot": "lunch"})
    assert api.get(f"/meals/count/{b}", params={"year": 2026, "month": 11}).json() == {"meals": 59}
    api.post("/expenses", json={"day": "2026-11-02", "item": "rice", "amount": 5950})
    bills = api.post("/bills/generate", json={"year": 2026, "month": 11}).json()
    assert bills[str(a)] == 3000.0 and bills[str(b)] == 2950.0
    assert api.post("/bills/pay", json={"member_id": a, "year": 2026, "month": 11}).status_code == 200
    assert api.get(f"/bills/{a}/2026/11").json()["paid"] == 3000.0
    assert api.sms.call_count == 2
    assert len(api.get("/notices").json()) >= 2

def test_error_mapping(api):
    assert member(api, phone="12").status_code == 422
    assert api.get("/bills/1/2026/11").status_code == 404
    a = member(api).json()["id"]
    assert api.post("/meals/off", json={"member_id": a, "day": "2026-11-01", "slot": "lunch"}).status_code == 409
    assert api.post("/bills/generate", json={"year": 2026, "month": 11, "strategy": "x"}).status_code == 422
    assert api.post("/bills/pay", json={"member_id": a, "year": 2026, "month": 11, "gateway": "x"}).status_code == 422

def test_stock_notice_and_home(api):
    api.put("/stock", json={"item": "oil", "qty": 3, "threshold": 2})
    assert api.post("/stock/use", json={"item": "oil", "qty": 1}).json() == {"left": 2}
    assert api.post("/notices", json={"title": "Eid feast", "body": "Friday"}).status_code == 201
    assert api.post("/meals/on", json={"member_id": 1, "day": "2026-11-20", "slot": "dinner"}).status_code == 404
    assert "HallMess" in api.get("/").text

def test_nagad_gateway_and_strategies(api):
    a = member(api).json()["id"]
    api.post("/expenses", json={"day": "2026-11-02", "item": "x", "amount": 1000})
    for s in ("fixed_plus_variable", "subsidized"):
        assert api.post("/bills/generate", json={"year": 2026, "month": 11, "strategy": s}).status_code == 200
    r = api.post("/bills/pay", json={"member_id": a, "year": 2026, "month": 11, "gateway": "nagad"})
    assert r.status_code == 200 and r.json()["txn"].startswith("NG")

def test_dashboard_lists_and_stats(api):
    a = member(api).json()["id"]
    api.post("/expenses", json={"day": "2026-11-02", "item": "rice", "amount": 600, "category": "grocery"})
    api.put("/stock", json={"item": "oil", "qty": 1, "threshold": 2})
    api.post("/meals/off", json={"member_id": a, "day": "2026-11-10", "slot": "dinner"})
    api.post("/bills/generate", json={"year": 2026, "month": 11})
    q = {"year": 2026, "month": 11}
    assert api.get("/expenses", params=q).json()[0]["item"] == "rice"
    assert api.get("/stock").json()[0]["low"] == 1
    assert api.get(f"/meals/off/{a}", params=q).json() == [{"day": "2026-11-10", "slot": "dinner"}]
    assert api.get("/monthly-bills/2026/11").json()[0]["settled"] == 0
    st = api.get("/stats", params=q).json()
    assert st["members"] == 1 and st["expenses"] == 600 and st["meals"] == 59 and st["low_stock"] == 1 and st["billed"] == 600
