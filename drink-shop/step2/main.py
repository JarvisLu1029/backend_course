from datetime import datetime

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import auth
from auth import current_user, require_role
from database import LogRow, OrderRow, UserRow, engine

app = FastAPI(title="飲料店點單 API")


class SignUp(BaseModel):
    username: str
    password: str


class OrderIn(BaseModel):
    drink: str
    sugar: str = "半糖"
    qty: int = 1


class Order(OrderIn):
    id: int
    done: bool
    user_id: int


class Log(BaseModel):
    user_id: int
    action: str
    order_id: int
    created_at: datetime


def find(db: Session, order_id: int, user: UserRow) -> OrderRow:
    row = db.get(OrderRow, order_id)
    # 客人只能看到自己的訂單；別人的訂單當作不存在
    if row is None or (user.role == "customer" and row.user_id != user.id):
        raise HTTPException(status_code=404, detail="找不到這張訂單")
    return row


def write_log(db: Session, user: UserRow, action: str, order_id: int) -> None:
    db.add(LogRow(user_id=user.id, action=action, order_id=order_id))


@app.get("/")
def home():
    return FileResponse("index.html")


# 客人自己註冊帳號
@app.post("/register", status_code=201)
def register(data: SignUp):
    try:
        auth.add_user(data.username, data.password, "customer")
    except IntegrityError:
        raise HTTPException(status_code=409, detail="這個帳號已經有人用了")
    return {"username": data.username, "role": "customer"}


# 登入：用帳號密碼換通行證
@app.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends()):
    token = auth.login(form.username, form.password)
    return {"access_token": token, "token_type": "bearer"}


# 登入後才能點單；訂單記在點單的人名下
@app.post("/orders", response_model=Order, status_code=201)
def create_order(order: OrderIn, user: UserRow = Depends(current_user)):
    with Session(engine) as db:
        row = OrderRow(
            drink=order.drink, sugar=order.sugar, qty=order.qty,
            user_id=user.id,  # 記下是誰點的
        )
        db.add(row)
        db.flush()  # 先拿到訂單編號，才能寫進紀錄
        write_log(db, user, "建立訂單", row.id)
        db.commit()
        db.refresh(row)
        return row


# 客人只看到自己的訂單，店員與店長看到全部
@app.get("/orders", response_model=list[Order])
def list_orders(user: UserRow = Depends(current_user)):
    with Session(engine) as db:
        query = select(OrderRow)
        if user.role == "customer":
            query = query.where(OrderRow.user_id == user.id)
        return db.scalars(query).all()


@app.get("/orders/{order_id}", response_model=Order)
def get_order(order_id: int, user: UserRow = Depends(current_user)):
    with Session(engine) as db:
        return find(db, order_id, user)


# 店員與店長才能標記完成
@app.patch("/orders/{order_id}/done", response_model=Order)
def finish_order(order_id: int, user: UserRow = Depends(require_role("staff", "manager"))):
    with Session(engine) as db:
        row = find(db, order_id, user)
        row.done = True
        write_log(db, user, "標記完成", order_id)
        db.commit()
        db.refresh(row)
        return row


# 只有店長能刪除訂單
@app.delete("/orders/{order_id}", status_code=204)
def delete_order(order_id: int, user: UserRow = Depends(require_role("manager"))):
    with Session(engine) as db:
        db.delete(find(db, order_id, user))
        write_log(db, user, "刪除訂單", order_id)
        db.commit()


# 只有店長能看操作紀錄
@app.get("/logs", response_model=list[Log])
def list_logs(user: UserRow = Depends(require_role("manager"))):
    with Session(engine) as db:
        return db.scalars(select(LogRow).order_by(LogRow.id)).all()
