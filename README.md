# Paper Trading Web Application

Full-stack educational trading dashboard.

## Stack
- React + Vite
- FastAPI
- SQLite
- Public CoinGecko prices
- Local paper trading engine

No exchange login or API key is required.

## Run backend

```powershell
cd backend
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open API docs: http://127.0.0.1:8000/docs

## Run frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

## Demo
Starts with $100,000 virtual USDT. Supports BUY/SELL, MARKET/LIMIT, positions, order history, P&L, virtual funds and reset.

## Interview
"I built a full-stack paper trading web application using React, FastAPI and SQLite. The frontend communicates with REST endpoints, the backend validates orders and maintains wallet/position state, and public market prices are used to simulate execution. No real orders are sent."

This project is intentionally paper trading only.
