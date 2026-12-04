import pytest
from datetime import date
from unittest.mock import Mock
from app.errors import Invalid
from app.notices import NoticeService, wire_observers
from app.patterns.billing_strategies import UniformRate
from app.patterns.notifications import NotificationFactory, InAppNotification, SmsNotification
from app.patterns.events import EventBus
from app.patterns.payment import DemoBkashClient, DemoNagadClient, BkashAdapter, NagadAdapter

def test_factory_channels(ctx):
    assert isinstance(NotificationFactory.create("in_app", db=ctx.db), InAppNotification)
    assert isinstance(NotificationFactory.create("sms", sender=Mock()), SmsNotification)
    with pytest.raises(ValueError):
        NotificationFactory.create("pigeon")

def test_sms_uses_injected_sender():
    sender = Mock(return_value="sent")
    assert NotificationFactory.create("sms", sender=sender).send("017", "hi") == "sent"
    sender.assert_called_once_with("017", "hi")

def test_observers_react_to_domain_events(ctx):
    sms = Mock()
    wire_observers(ctx.bus, ctx.db, ctx.members, sms)
    a = ctx.members.add("A", "1", "01711111111")
    ctx.bazaar.add_expense(date(2026, 11, 3), "x", 600)
    ctx.bazaar.set_stock("rice", 4, 3); ctx.bazaar.use_stock("rice", 1)
    ctx.billing.generate(2026, 11, UniformRate())
    sms.assert_called_once_with("01711111111", "Hall mess bill 11/2026: BDT 600.0")
    titles = [n["body"] for n in NoticeService(ctx.db).all()]
    assert any("Low stock: rice" in t for t in titles) and any("Bills for 11/2026" in t for t in titles)

def test_event_bus_isolated():
    bus, h = EventBus(), Mock()
    bus.subscribe("a", h); bus.publish("b", {}); h.assert_not_called()
    bus.publish("a", {"x": 1}); h.assert_called_once_with({"x": 1})

def test_notice_requires_title(ctx):
    with pytest.raises(Invalid):
        NoticeService(ctx.db).post(" ", "body")

def test_demo_clients_work_through_adapters():
    assert BkashAdapter(DemoBkashClient()).charge("017", 5).startswith("BK")
    assert NagadAdapter(DemoNagadClient()).charge("017", 5).startswith("NG")
