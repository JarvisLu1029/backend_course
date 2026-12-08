from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

app = FastAPI(title="飲料店點單 API")

# 連線字串：想換資料庫，只要改這一行
engine = create_engine("sqlite:///orders.db")


class Base(DeclarativeBase):
    pass


# 資料表：訂單簿裡每一列長什麼樣子
class OrderRow(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    drink: Mapped[str] = mapped_column(String(50))
    sugar: Mapped[str] = mapped_column(String(10))
    qty: Mapped[int]
    done: Mapped[bool] = mapped_column(default=False)


# 資料表不存在的話，就建立它
Base.metadata.create_all(engine)


# 客人送來的點單
class OrderIn(BaseModel):
    drink: str
    sugar: str = "半糖"
    qty: int = 1


# 存好之後，回給客人的訂單
class Order(OrderIn):
    id: int
    done: bool


def find(db: Session, order_id: int) -> OrderRow:
    row = db.get(OrderRow, order_id)
    if row is None:
        raise HTTPException(status_code=404, detail="找不到這張訂單")
    return row


@app.get("/")
def home():
    return FileResponse("index.html")


@app.post("/orders", response_model=Order, status_code=201)
def create_order(order: OrderIn):
    with Session(engine) as db:
        row = OrderRow(drink=order.drink, sugar=order.sugar, qty=order.qty)
        db.add(row)
        db.commit()
        db.refresh(row)
        return row


@app.get("/orders", response_model=list[Order])
def list_orders():
    with Session(engine) as db:
        return db.scalars(select(OrderRow)).all()


@app.get("/orders/{order_id}", response_model=Order)
def get_order(order_id: int):
    with Session(engine) as db:
        return find(db, order_id)


@app.patch("/orders/{order_id}/done", response_model=Order)
def finish_order(order_id: int):
    with Session(engine) as db:
        row = find(db, order_id)
        row.done = True
        db.commit()
        db.refresh(row)
        return row


@app.delete("/orders/{order_id}", status_code=204)
def delete_order(order_id: int):
    with Session(engine) as db:
        db.delete(find(db, order_id))
        db.commit()
