from datetime import date, datetime
from pathlib import Path as FilePath
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi import Path, Query
from pydantic import BaseModel, ConfigDict, Field

from app.db import Database
from app.errors import AppError, Invalid
from app.members import MemberService
from app.meals import MealService
from app.bazaar import BazaarService
from app.billing import BillingService
from app.notices import NoticeService, wire_observers
from app.patterns.events import EventBus
from app.patterns.billing_strategies import STRATEGIES
from app.patterns.payment import BkashAdapter, NagadAdapter, DemoBkashClient, DemoNagadClient

class MemberIn(BaseModel):
    name: str = Field(min_length=1, max_length=80); room: str = Field(min_length=1, max_length=20); phone: str = Field(pattern=r"^[0-9]{11}$")
class MealIn(BaseModel):
    member_id: int = Field(ge=1, le=10**9); day: date = Field(ge=date(2000,1,1), le=date(2100,12,31)); slot: str = Field(pattern="^(lunch|dinner)$")
class ExpenseIn(BaseModel):
    day: date = Field(ge=date(2000,1,1), le=date(2100,12,31)); item: str; amount: float = Field(gt=0, le=10**9); category: str = "grocery"
class StockIn(BaseModel):
    model_config = ConfigDict(strict=True)   # found by Schemathesis: bool was silently coerced to 0.0
    item: str; qty: float = Field(ge=0, le=10**9); threshold: float = Field(ge=0, le=10**9)
class UseIn(BaseModel):
    item: str; qty: float = Field(gt=0, le=10**9)
class GenerateIn(BaseModel):
    year: int = Field(ge=2000, le=2100); month: int = Field(ge=1, le=12); strategy: str = Field(default="uniform", pattern="^(uniform|fixed_plus_variable|subsidized)$")
class PayIn(BaseModel):
    member_id: int = Field(ge=1, le=10**9); year: int = Field(ge=2000, le=2100); month: int = Field(ge=1, le=12); gateway: str = "bkash"
class NoticeIn(BaseModel):
    title: str = Field(min_length=1); body: str = ""

PAGE = (FilePath(__file__).with_name("index.html")).read_text(encoding="utf-8")

YEAR = Query(ge=2000, le=2100)
MONTH = Query(ge=1, le=12)

def create_app(db_path=":memory:", sms_sender=None, clock=datetime.now):
    db, bus = Database(db_path), EventBus()
    members = MemberService(db)
    meals = MealService(db, members, bus, clock=clock)
    bazaar = BazaarService(db, bus)
    billing = BillingService(db, members, meals, bazaar, bus)
    notices = NoticeService(db)
    wire_observers(bus, db, members, sms_sender or (lambda phone, msg: "sms:sandbox"))
    gateways = {"bkash": BkashAdapter(DemoBkashClient()), "nagad": NagadAdapter(DemoNagadClient())}

    app = FastAPI(title="HallMess API", version="1.0",
                  description="Hostel dining: meal on/off, bazaar, billing, notices.",
                  responses={400: {"description": "Malformed request body"}, 402: {"description": "Payment failed"}, 404: {"description": "Not found"}, 409: {"description": "Meal cutoff passed"}, 422: {"description": "Validation error"}})

    @app.exception_handler(AppError)
    async def handle(_: Request, e: AppError):
        return JSONResponse(status_code=e.status, content={"detail": e.message})

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def home(): return PAGE

    @app.post("/members", status_code=201, tags=["members"])
    def add_member(b: MemberIn): return {"id": members.add(b.name, b.room, b.phone)}
    @app.get("/members", tags=["members"])
    def list_members(): return members.all()

    @app.post("/meals/off", tags=["meals"])
    def meal_off(b: MealIn): meals.turn_off(b.member_id, b.day, b.slot); return {"ok": True}
    @app.post("/meals/on", tags=["meals"])
    def meal_on(b: MealIn): meals.turn_on(b.member_id, b.day, b.slot); return {"ok": True}
    @app.get("/meals/count/{member_id}", tags=["meals"])
    def count(member_id: int = Path(ge=1, le=10**9), year: int = Query(ge=2000, le=2100), month: int = Query(ge=1, le=12)): return {"meals": meals.count(member_id, year, month)}

    @app.post("/expenses", status_code=201, tags=["bazaar"])
    def expense(b: ExpenseIn): return {"id": bazaar.add_expense(b.day, b.item, b.amount, b.category)}
    @app.put("/stock", tags=["bazaar"])
    def stock(b: StockIn): bazaar.set_stock(b.item, b.qty, b.threshold); return {"ok": True}
    @app.post("/stock/use", tags=["bazaar"])
    def use(b: UseIn): return {"left": bazaar.use_stock(b.item, b.qty)}

    @app.post("/bills/generate", tags=["billing"])
    def generate(b: GenerateIn):
        if b.strategy not in STRATEGIES: raise Invalid("unknown strategy")
        return billing.generate(b.year, b.month, STRATEGIES[b.strategy]())
    @app.get("/bills/{member_id}/{year}/{month}", tags=["billing"])
    def bill(member_id: int = Path(ge=1, le=10**9), year: int = Path(ge=2000, le=2100), month: int = Path(ge=1, le=12)): return billing.get(member_id, year, month)
    @app.post("/bills/pay", tags=["billing"])
    def pay(b: PayIn):
        if b.gateway not in gateways: raise Invalid("unknown gateway")
        return {"txn": billing.pay(b.member_id, b.year, b.month, gateways[b.gateway])}

    @app.get("/expenses", tags=["bazaar"])
    def list_expenses(year: int = YEAR, month: int = MONTH): return bazaar.list_expenses(year, month)
    @app.get("/stock", tags=["bazaar"])
    def list_stock(): return bazaar.list_stock()
    @app.get("/meals/off/{member_id}", tags=["meals"])
    def meals_off(member_id: int = Path(ge=1, le=10**9), year: int = YEAR, month: int = MONTH): return meals.off_list(member_id, year, month)
    @app.get("/monthly-bills/{year}/{month}", tags=["billing"])
    def bills_of_month(year: int = Path(ge=2000, le=2100), month: int = Path(ge=1, le=12)): return billing.list_month(year, month)
    @app.get("/stats", tags=["dashboard"])
    def stats(year: int = YEAR, month: int = MONTH):
        ms = members.all(); bl = billing.list_month(year, month)
        return {"members": len(ms), "expenses": bazaar.total(year, month),
                "meals": sum(meals.count(m["id"], year, month) for m in ms),
                "low_stock": sum(1 for x in bazaar.list_stock() if x["low"]),
                "billed": round(sum(x["amount"] for x in bl), 2), "collected": round(sum(x["paid"] for x in bl), 2)}

    @app.post("/notices", status_code=201, tags=["notices"])
    def post_notice(b: NoticeIn): return {"id": notices.post(b.title, b.body)}
    @app.get("/notices", tags=["notices"])
    def list_notices(): return notices.all()

    return app

app = create_app("hallmess.db")
