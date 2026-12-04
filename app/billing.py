from app.errors import Invalid, NotFound

class BillingService:
    def __init__(self, db, members, meals, bazaar, bus):
        self.db, self.members, self.meals, self.bazaar, self.bus = db, members, meals, bazaar, bus

    def generate(self, year, month, strategy):
        members = self.members.all()
        if not members:
            raise Invalid("no members to bill")
        counts = {m["id"]: self.meals.count(m["id"], year, month) for m in members}
        bills = strategy.compute(self.bazaar.total(year, month), counts)
        for mid, amt in bills.items():
            self.db.execute("INSERT INTO bills(member_id,year,month,amount) VALUES(?,?,?,?) "
                            "ON CONFLICT(member_id,year,month) DO UPDATE SET amount=?", (mid, year, month, amt, amt))
        self.bus.publish("bill_generated", {"year": year, "month": month, "bills": bills})
        return bills

    def get(self, member_id, year, month):
        rows = self.db.query("SELECT * FROM bills WHERE member_id=? AND year=? AND month=?", (member_id, year, month))
        if not rows:
            raise NotFound("bill not generated")
        return rows[0]

    def list_month(self, year, month):
        return self.db.query("SELECT b.member_id, m.name, m.room, b.amount, b.paid, b.paid >= b.amount AS settled "
                             "FROM bills b JOIN members m ON m.id=b.member_id WHERE b.year=? AND b.month=? ORDER BY m.name", (year, month))

    def pay(self, member_id, year, month, gateway):
        member, bill = self.members.get(member_id), self.get(member_id, year, month)
        due = round(bill["amount"] - bill["paid"], 2)
        if due <= 0:
            raise Invalid("nothing due")
        txn = gateway.charge(member["phone"], due)          # may raise PaymentFailed
        self.db.execute("UPDATE bills SET paid=amount WHERE member_id=? AND year=? AND month=?", (member_id, year, month))
        self.db.execute("INSERT INTO payments(member_id,year,month,amount,txn) VALUES(?,?,?,?,?)", (member_id, year, month, due, txn))
        self.bus.publish("payment_received", {"member_id": member_id, "amount": due, "txn": txn})
        return txn
