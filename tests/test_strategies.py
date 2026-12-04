import pytest
from app.patterns.billing_strategies import UniformRate, FixedPlusVariable, Subsidized

COUNTS = {1: 60, 2: 40}

def test_uniform_splits_by_meals():
    assert UniformRate().compute(10000, COUNTS) == {1: 6000.0, 2: 4000.0}

def test_uniform_zero_meals():
    assert UniformRate().compute(500, {1: 0}) == {1: 0}

def test_fixed_plus_variable():
    r = FixedPlusVariable(0.2).compute(10000, COUNTS)          # fixed 2000 -> 1000 each, variable 8000
    assert r == {1: 5800.0, 2: 4200.0}

def test_fixed_fraction_validated():
    with pytest.raises(ValueError):
        FixedPlusVariable(1.5)

def test_subsidy_floor_at_zero():
    assert Subsidized(500).compute(1000, COUNTS) == {1: 100.0, 2: 0}

def test_total_is_conserved():
    for s in (UniformRate(), FixedPlusVariable()):
        assert round(sum(s.compute(7777, {1: 10, 2: 20, 3: 30}).values()), 0) == 7777
