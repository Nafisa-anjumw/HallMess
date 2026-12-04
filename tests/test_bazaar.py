import pytest
from datetime import date
from unittest.mock import Mock
from app.errors import Invalid, NotFound

def test_monthly_total(ctx):
    ctx.bazaar.add_expense(date(2026, 11, 2), "rice", 1200)
    ctx.bazaar.add_expense(date(2026, 11, 9), "fish", 800.5)
    ctx.bazaar.add_expense(date(2026, 10, 30), "old", 999)
    assert ctx.bazaar.total(2026, 11) == 2000.5

def test_negative_expense(ctx):
    with pytest.raises(Invalid):
        ctx.bazaar.add_expense(date(2026, 11, 2), "x", 0)

def test_low_stock_event_fires_at_threshold(ctx):
    h = Mock(); ctx.bus.subscribe("low_stock", h)
    ctx.bazaar.set_stock("rice", 10, 3)
    ctx.bazaar.use_stock("rice", 5); h.assert_not_called()
    ctx.bazaar.use_stock("rice", 2); h.assert_called_once_with({"item": "rice", "left": 3})

@pytest.mark.parametrize("item,qty,exc", [("ghost", 1, NotFound), ("rice", 99, Invalid), ("rice", -1, Invalid)])
def test_use_stock_errors(ctx, item, qty, exc):
    ctx.bazaar.set_stock("rice", 10, 3)
    with pytest.raises(exc):
        ctx.bazaar.use_stock(item, qty)

def test_set_stock_upsert_and_validation(ctx):
    ctx.bazaar.set_stock("oil", 5, 1); ctx.bazaar.set_stock("oil", 8, 2)
    assert ctx.db.query("SELECT qty FROM stock WHERE item='oil'")[0]["qty"] == 8
    with pytest.raises(Invalid):
        ctx.bazaar.set_stock("oil", -1, 0)
def test_rejects_unknown_category(ctx):
    with pytest.raises(Invalid):
        ctx.bazaar.add_expense(date(2026, 11, 2), "rice", 100, "banana")