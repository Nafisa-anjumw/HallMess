import pytest
from datetime import datetime
from unittest.mock import Mock
from app.db import Database
from app.members import MemberService
from app.meals import MealService
from app.bazaar import BazaarService
from app.billing import BillingService
from app.patterns.events import EventBus

@pytest.fixture
def ctx():
    db, bus = Database(), EventBus()
    clock = Mock(return_value=datetime(2026, 11, 1, 8, 0))     # mocked time
    members = MemberService(db)
    meals = MealService(db, members, bus, clock=clock)
    bazaar = BazaarService(db, bus)
    billing = BillingService(db, members, meals, bazaar, bus)
    return type("Ctx", (), dict(db=db, bus=bus, clock=clock, members=members, meals=meals, bazaar=bazaar, billing=billing))
