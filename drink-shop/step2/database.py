import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from sqlalchemy import ForeignKey, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# 把 .env 檔案裡的設定讀進來
load_dotenv()

# 連線字串放在 .env；沒設定就用 SQLite
engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///orders.db"))


class Base(DeclarativeBase):
    pass


# 使用者：每個人一列
class UserRow(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(30), unique=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(10))  # customer 客人 / staff 店員 / manager 店長


# 訂單：user_id 指向 users 資料表，記下是誰點的
class OrderRow(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    drink: Mapped[str] = mapped_column(String(50))
    sugar: Mapped[str] = mapped_column(String(10))
    qty: Mapped[int]
    done: Mapped[bool] = mapped_column(default=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))


# 操作紀錄：誰、在什麼時候、對哪張訂單做了什麼
class LogRow(Base):
    __tablename__ = "logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(20))
    order_id: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc))


Base.metadata.create_all(engine)
