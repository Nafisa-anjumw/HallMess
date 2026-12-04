import pytest
from datetime import date
from unittest.mock import Mock
from app.errors import PaymentFailed, Invalid, NotFound
from app.patterns.billing_strategies import UniformRate
from app.patterns.payment import BkashAdapter, NagadAdapter

def setup(ctx):
    a = ctx.members.add("A", "1", "01711111111"); b = ctx.members.add("B", "2", "01722222222")
    ctx.bazaar.add_expense(date(2026, 11, 3), "bazaar", 6000)
    return a, b

def test_generate_persists_bills(ctx):
    a, b = setup(ctx)
    assert ctx.billing.generate(2026, 11, UniformRate()) == {a: 3000.0, b: 3000.0}
    assert ctx.billing.get(a, 2026, 11)["paid"] == 0

def test_generate_without_members(ctx):
    with pytest.raises(Invalid):
        ctx.billing.generate(2026, 11, UniformRate())

def test_regenerate_updates_not_duplicates(ctx):
    a, _ = setup(ctx)
    ctx.billing.generate(2026, 11, UniformRate()); ctx.billing.generate(2026, 11, UniformRate())
    assert len(ctx.db.query("SELECT * FROM bills")) == 2

def test_missing_bill(ctx):
    a, _ = setup(ctx)
    with pytest.raises(NotFound):
        ctx.billing.get(a, 2026, 11)

def test_pay_with_mocked_bkash_client(ctx):
    a, _ = setup(ctx); ctx.billing.generate(2026, 11, UniformRate())
    client = Mock(); client.create_payment.return_value = {"statusCode": "0000", "trxID": "BK123"}
    assert ctx.billing.pay(a, 2026, 11, BkashAdapter(client)) == "BK123"
    client.create_payment.assert_called_once_with(msisdn="01711111111", amount_bdt=3000.0)
    assert ctx.billing.get(a, 2026, 11)["paid"] == 3000.0
    with pytest.raises(Invalid):                                   # double payment
        ctx.billing.pay(a, 2026, 11, BkashAdapter(client))

def test_failed_payment_leaves_bill_unpaid(ctx):
    a, _ = setup(ctx); ctx.billing.generate(2026, 11, UniformRate())
    client = Mock(); client.create_payment.return_value = {"statusCode": "2001", "statusMessage": "Insufficient balance"}
    with pytest.raises(PaymentFailed):
        ctx.billing.pay(a, 2026, 11, BkashAdapter(client))
    assert ctx.billing.get(a, 2026, 11)["paid"] == 0
    assert ctx.db.query("SELECT * FROM payments") == []

def test_nagad_adapter_success_and_failure():
    ok = Mock(); ok.initiate.return_value = {"status": "Success", "payment_ref_id": "NG9"}
    assert NagadAdapter(ok).charge("017", 10) == "NG9"
    bad = Mock(); bad.initiate.return_value = {"status": "Failed", "message": "nope"}
    with pytest.raises(PaymentFailed):
        NagadAdapter(bad).charge("017", 10)
