# 飲料店點單 API：教學範例

搭配簡報「用 Claude 打造後端服務」使用。

## step1：點單 API 與網頁（簡報第 5 章）

    cd step1
    pip install -r requirements.txt
    uvicorn main:app --reload

打開 http://127.0.0.1:8000/ 點單，或到 http://127.0.0.1:8000/docs 測試 API。

對照組（簡報第 1 章開場示範）：直接用瀏覽器打開 `no-backend.html`（不用啟動伺服器）。它長得跟點單網頁一樣，但沒有後端，訂單只存在網頁的記憶體裡，重新整理就消失。

## step2：加上登入與權限（簡報第 6 章）

    cd step2
    pip install -r requirements.txt

1. 把 `.env.example` 複製成 `.env`，並把 SECRET_KEY 換成自己產生的金鑰：

       python -c "import secrets; print(secrets.token_hex(32))"

2. 建立店員與店長帳號（客人可以在網頁或 POST /register 自己註冊）：

       python create_user.py amy staff
       python create_user.py boss manager

3. 啟動：`uvicorn main:app --reload`，到 /docs 按右上角 Authorize 登入。

資料表：users（使用者）、orders（訂單，user_id 記下是誰點的）、logs（操作紀錄）。

權限：所有人都要先登入。客人可以點單、只看得到自己的訂單；店員與店長看得到全部訂單、能標記完成；只有店長能刪除訂單與查看操作紀錄（GET /logs）。
