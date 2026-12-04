import pytest
from datetime import date, datetime
from unittest.mock import Mock
from app.errors import CutoffPassed, Invalid

def add(ctx): return ctx.members.add("Rafi", "B-1", "01712345678")

def test_default_is_all_meals_on(ctx):
    assert ctx.meals.count(add(ctx), 2026, 11) == 60          # 30 days * 2

def test_turn_off_reduces_count(ctx):
    m = add(ctx)
    ctx.meals.turn_off(m, date(2026, 11, 5), "lunch")
    ctx.meals.turn_off(m, date(2026, 11, 5), "lunch")          # idempotent
    assert ctx.meals.count(m, 2026, 11) == 59

def test_turn_on_restores(ctx):
    m = add(ctx)
    ctx.meals.turn_off(m, date(2026, 11, 5), "dinner")
    ctx.meals.turn_on(m, date(2026, 11, 5), "dinner")
    assert ctx.meals.count(m, 2026, 11) == 60

def test_cutoff_blocks_late_change(ctx):
    m = add(ctx)
    ctx.clock.return_value = datetime(2026, 11, 5, 8, 0)       # lunch 13:00 - 6h = 07:00 cutoff passed
    with pytest.raises(CutoffPassed):
        ctx.meals.turn_off(m, date(2026, 11, 5), "lunch")

def test_cutoff_allows_just_before(ctx):
    m = add(ctx)
    ctx.clock.return_value = datetime(2026, 11, 5, 6, 59)
    ctx.meals.turn_off(m, date(2026, 11, 5), "lunch")

def test_bad_slot(ctx):
    with pytest.raises(Invalid):
        ctx.meals.turn_off(add(ctx), date(2026, 11, 5), "breakfast")

def test_publishes_event(ctx):
    handler = Mock()
    ctx.bus.subscribe("meal_off", handler)
    m = add(ctx)
    ctx.meals.turn_off(m, date(2026, 11, 9), "dinner")
    handler.assert_called_once_with({"member_id": m, "day": "2026-11-09", "slot": "dinner"})
