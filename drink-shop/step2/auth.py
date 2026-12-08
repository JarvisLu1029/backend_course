import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import UserRow, engine

# 簽通行證用的印章，放在 .env，不寫進程式
SECRET_KEY = os.environ["SECRET_KEY"]

hasher = PasswordHash.recommended()
oauth2 = OAuth2PasswordBearer(tokenUrl="login")


def add_user(username: str, password: str, role: str) -> None:
    """建立帳號：資料庫只存密碼的雜湊，不存密碼本身。"""
    with Session(engine) as db:
        db.add(UserRow(username=username, password_hash=hasher.hash(password), role=role))
        db.commit()


def login(username: str, password: str) -> str:
    """帳號密碼正確，就發一張 8 小時有效的通行證。"""
    with Session(engine) as db:
        user = db.scalar(select(UserRow).where(UserRow.username == username))
        if user is None or not hasher.verify(password, user.password_hash):
            raise HTTPException(status_code=401, detail="帳號或密碼錯誤")
        ticket = {
            "sub": user.username,
            "exp": datetime.now(timezone.utc) + timedelta(hours=8),
        }
        return jwt.encode(ticket, SECRET_KEY, algorithm="HS256")


def current_user(token: str = Depends(oauth2)) -> UserRow:
    """檢查通行證，找出是哪一位使用者；印章不對或過期就回 401。"""
    try:
        username = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])["sub"]
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="通行證無效或已過期")
    with Session(engine) as db:
        user = db.scalar(select(UserRow).where(UserRow.username == username))
    if user is None:
        raise HTTPException(status_code=401, detail="找不到這個帳號")
    return user


def require_role(*roles: str):
    """只讓指定角色通過，其他人回 403。"""

    def check(user: UserRow = Depends(current_user)) -> UserRow:
        if user.role not in roles:
            raise HTTPException(status_code=403, detail="你的角色不能做這件事")
        return user

    return check
