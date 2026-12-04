from abc import ABC, abstractmethod
from app.errors import PaymentFailed

class PaymentGateway(ABC):
    @abstractmethod
    def charge(self, phone, amount):
        """Returns a transaction id or raises PaymentFailed."""

class BkashAdapter(PaymentGateway):
    """ADAPTER pattern (structural): bKash-style client -> our interface."""
    def __init__(self, client):
        self.client = client
    def charge(self, phone, amount):
        resp = self.client.create_payment(msisdn=phone, amount_bdt=amount)
        if resp.get("statusCode") != "0000":
            raise PaymentFailed(resp.get("statusMessage", "bKash declined"))
        return resp["trxID"]

class NagadAdapter(PaymentGateway):
    def __init__(self, client):
        self.client = client
    def charge(self, phone, amount):
        resp = self.client.initiate(number=phone, amt=amount)
        if resp.get("status") != "Success":
            raise PaymentFailed(resp.get("message", "Nagad declined"))
        return resp["payment_ref_id"]

# Sandbox clients so the demo app runs without real merchant credentials.
class DemoBkashClient:
    def create_payment(self, msisdn, amount_bdt):
        return {"statusCode": "0000", "trxID": f"BK{abs(hash((msisdn, amount_bdt))) % 10**8:08d}"}

class DemoNagadClient:
    def initiate(self, number, amt):
        return {"status": "Success", "payment_ref_id": f"NG{abs(hash((number, amt))) % 10**8:08d}"}
