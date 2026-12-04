import calendar
from datetime import datetime, time, timedelta
from app.errors import CutoffPassed, Invalid

SLOT_START_HOUR = {"lunch": 13, "dinner": 20}

class MealService:
    """Members switch meals off before a cutoff; everything else is ON by default."""
    def __init__(self, db, members, bus, clock=datetime.now, cutoff_hours=6):
        self.db, self.members, self.bus = db, members, bus
        self.clock, self.cutoff_hours = clock, cutoff_hours

    def _check(self, member_id, day, slot):
        self.members.get(member_id)
        if slot not in SLOT_START_HOUR:
            raise Invalid("slot must be lunch or dinner")
        start = datetime.combine(day, time(SLOT_START_HOUR[slot]))
        if self.clock() > start - timedelta(hours=self.cutoff_hours):
            raise CutoffPassed(f"{slot} on {day} closed {self.cutoff_hours}h before serving")

    def turn_off(self, member_id, day, slot):
        self._check(member_id, day, slot)
        self.db.execute("INSERT OR IGNORE INTO meal_off VALUES(?,?,?)", (member_id, day.isoformat(), slot))
        self.bus.publish("meal_off", {"member_id": member_id, "day": day.isoformat(), "slot": slot})

    def turn_on(self, member_id, day, slot):
        self._check(member_id, day, slot)
        self.db.execute("DELETE FROM meal_off WHERE member_id=? AND day=? AND slot=?", (member_id, day.isoformat(), slot))

    def off_list(self, member_id, year, month):
        self.members.get(member_id)
        return self.db.query("SELECT day, slot FROM meal_off WHERE member_id=? AND day LIKE ? ORDER BY day, slot",
                             (member_id, f"{year:04d}-{month:02d}-%"))

    def count(self, member_id, year, month):
        self.members.get(member_id)
        days = calendar.monthrange(year, month)[1]
        off = self.db.query("SELECT COUNT(*) c FROM meal_off WHERE member_id=? AND day LIKE ?",
                            (member_id, f"{year:04d}-{month:02d}-%"))[0]["c"]
        return days * 2 - off
