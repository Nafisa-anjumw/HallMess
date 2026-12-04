from app.errors import Invalid
from app.patterns.notifications import NotificationFactory

class NoticeService:
    def __init__(self, db):
        self.db = db
    def post(self, title, body):
        if not title.strip():
            raise Invalid("title required")
        return self.db.execute("INSERT INTO notices(title,body,channel) VALUES(?,?,'manual')", (title, body)).lastrowid
    def all(self):
        return self.db.query("SELECT * FROM notices ORDER BY id DESC")

def wire_observers(bus, db, members, sms_sender):
    """Subscribe notification handlers to domain events (Observer + Factory together)."""
    in_app = NotificationFactory.create("in_app", db=db)
    sms = NotificationFactory.create("sms", sender=sms_sender)

    bus.subscribe("low_stock", lambda e: in_app.send("manager", f"Low stock: {e['item']} ({e['left']} left)"))

    def on_bill(e):
        for mid, amt in e["bills"].items():
            sms.send(members.get(mid)["phone"], f"Hall mess bill {e['month']}/{e['year']}: BDT {amt}")
        in_app.send("all", f"Bills for {e['month']}/{e['year']} are ready")
    bus.subscribe("bill_generated", on_bill)

    bus.subscribe("payment_received", lambda e: in_app.send(f"member {e['member_id']}", f"Payment BDT {e['amount']} received, txn {e['txn']}"))
