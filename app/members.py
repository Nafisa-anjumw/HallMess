from app.errors import NotFound, Invalid

class MemberService:
    def __init__(self, db):
        self.db = db

    def add(self, name, room, phone):
        if not name.strip() or not room.strip():
            raise Invalid("name and room are required")
        if not (phone.isascii() and phone.isdigit() and len(phone) == 11):
            raise Invalid("phone must be 11 digits")
        return self.db.execute("INSERT INTO members(name,room,phone) VALUES(?,?,?)",
                               (name.strip(), room.strip(), phone)).lastrowid

    def get(self, member_id):
        rows = self.db.query("SELECT * FROM members WHERE id=?", (member_id,))
        if not rows:
            raise NotFound(f"member {member_id} not found")
        return rows[0]

    def all(self):
        return self.db.query("SELECT * FROM members ORDER BY id")

    def delete(self, member_id):
        self.get(member_id)
        self.db.execute("DELETE FROM members WHERE id=?", (member_id,))