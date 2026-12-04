import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS members(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, room TEXT NOT NULL, phone TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS meal_off(member_id INTEGER NOT NULL, day TEXT NOT NULL, slot TEXT NOT NULL, PRIMARY KEY(member_id, day, slot));
CREATE TABLE IF NOT EXISTS expenses(id INTEGER PRIMARY KEY AUTOINCREMENT, day TEXT NOT NULL, item TEXT NOT NULL, amount REAL NOT NULL, category TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS stock(item TEXT PRIMARY KEY, qty REAL NOT NULL, threshold REAL NOT NULL);
CREATE TABLE IF NOT EXISTS bills(member_id INTEGER NOT NULL, year INTEGER NOT NULL, month INTEGER NOT NULL, amount REAL NOT NULL, paid REAL NOT NULL DEFAULT 0, PRIMARY KEY(member_id, year, month));
CREATE TABLE IF NOT EXISTS payments(id INTEGER PRIMARY KEY AUTOINCREMENT, member_id INTEGER NOT NULL, year INTEGER, month INTEGER, amount REAL, txn TEXT);
CREATE TABLE IF NOT EXISTS notices(id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, body TEXT NOT NULL, channel TEXT NOT NULL);
"""

class Database:
    """Thin SQLite wrapper. Pass a file path for persistence, ':memory:' for tests."""
    def __init__(self, path=":memory:"):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)

    def execute(self, sql, params=()):
        cur = self.conn.execute(sql, params)
        self.conn.commit()
        return cur

    def query(self, sql, params=()):
        return [dict(r) for r in self.conn.execute(sql, params).fetchall()]
