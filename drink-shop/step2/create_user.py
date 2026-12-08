"""建立帳號：python create_user.py 帳號 角色（customer、staff 或 manager）"""
import sys
from getpass import getpass

from auth import add_user

username, role = sys.argv[1], sys.argv[2]
if role not in ("customer", "staff", "manager"):
    sys.exit("角色只能是 customer、staff 或 manager")

add_user(username, getpass("設定密碼："), role)
print(f"已建立帳號 {username}（{role}）")
