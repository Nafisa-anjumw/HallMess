from app.errors import Invalid, NotFound

ALLOWED_CATEGORIES = ("grocery", "gas", "salary", "other")


class BazaarService:
    """Daily market expenses and kitchen stock."""
    def __init__(self, db, bus):
        self.db, self.bus = db, bus

    def add_expense(self, day, item, amount, category="grocery"):
        if amount <= 0:
            raise Invalid("amount must be positive")
        if category not in ALLOWED_CATEGORIES:
            raise Invalid("category must be one of: " + ", ".join(ALLOWED_CATEGORIES))
        return self.db.execute("INSERT INTO expenses(day,item,amount,category) VALUES(?,?,?,?)",
                               (day.isoformat(), item, amount, category)).lastrowid

    def total(self, year, month):
        r = self.db.query("SELECT COALESCE(SUM(amount),0) s FROM expenses WHERE day LIKE ?", (f"{year:04d}-{month:02d}-%",))
        return r[0]["s"]

    def list_expenses(self, year, month):
        return self.db.query("SELECT * FROM expenses WHERE day LIKE ? ORDER BY day DESC, id DESC", (f"{year:04d}-{month:02d}-%",))

    def list_stock(self):
        return self.db.query("SELECT item, qty, threshold, qty <= threshold AS low FROM stock ORDER BY item")

    def set_stock(self, item, qty, threshold):
        if qty < 0 or threshold < 0:
            raise Invalid("qty and threshold must be >= 0")
        self.db.execute("INSERT INTO stock VALUES(?,?,?) ON CONFLICT(item) DO UPDATE SET qty=?, threshold=?",
                        (item, qty, threshold, qty, threshold))

    def use_stock(self, item, qty):
        rows = self.db.query("SELECT * FROM stock WHERE item=?", (item,))
        if not rows:
            raise NotFound(f"no stock item {item}")
        left = rows[0]["qty"] - qty
        if qty <= 0 or left < 0:
            raise Invalid("invalid quantity")
        self.db.execute("UPDATE stock SET qty=? WHERE item=?", (left, item))
        if left <= rows[0]["threshold"]:
            self.bus.publish("low_stock", {"item": item, "left": left})
        return left