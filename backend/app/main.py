from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from pathlib import Path
from datetime import datetime, timezone
import sqlite3, requests, uuid, logging

DB_PATH = Path(__file__).resolve().parent.parent / "trading.db"
app = FastAPI(title="Paper Trading API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173","http://127.0.0.1:5173"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
COIN_IDS={"BTCUSDT":"bitcoin","ETHUSDT":"ethereum","BNBUSDT":"binancecoin","SOLUSDT":"solana"}
logging.basicConfig(level=logging.INFO)

def db():
    c=sqlite3.connect(DB_PATH); c.row_factory=sqlite3.Row; return c

def init_db():
    c=db()
    c.execute("CREATE TABLE IF NOT EXISTS wallet (id INTEGER PRIMARY KEY CHECK(id=1), usdt REAL NOT NULL)")
    c.execute("CREATE TABLE IF NOT EXISTS positions (symbol TEXT PRIMARY KEY, quantity REAL NOT NULL, avg_price REAL NOT NULL)")
    c.execute("CREATE TABLE IF NOT EXISTS orders (id TEXT PRIMARY KEY,symbol TEXT,side TEXT,order_type TEXT,quantity REAL,price REAL,status TEXT,created_at TEXT)")
    if c.execute("SELECT COUNT(*) FROM wallet").fetchone()[0]==0: c.execute("INSERT INTO wallet VALUES(1,100000)")
    c.commit(); c.close()
init_db()

class Funds(BaseModel): amount: float=Field(gt=0,le=10_000_000)
class Order(BaseModel):
    symbol:str; side:str; order_type:str; quantity:float=Field(gt=0); price:float|None=Field(default=None,gt=0)

def prices():
    try:
        r=requests.get("https://api.coingecko.com/api/v3/simple/price",params={"ids":",".join(COIN_IDS.values()),"vs_currencies":"usd"},timeout=5); r.raise_for_status(); x=r.json()
        return {s:float(x.get(i,{}).get("usd",0)) for s,i in COIN_IDS.items()}
    except requests.RequestException:
        return {"BTCUSDT":100000.0,"ETHUSDT":3500.0,"BNBUSDT":700.0,"SOLUSDT":150.0}

@app.get("/")
def root(): return {"message":"Paper Trading API is running"}

@app.get("/api/prices")
def get_prices(): return {"prices":prices(),"updated_at":datetime.now(timezone.utc).isoformat()}

@app.get("/api/account")
def account():
    c=db(); cash=c.execute("SELECT usdt FROM wallet WHERE id=1").fetchone()["usdt"]
    ps=[dict(x) for x in c.execute("SELECT * FROM positions WHERE quantity>0").fetchall()]
    os=[dict(x) for x in c.execute("SELECT * FROM orders ORDER BY created_at DESC LIMIT 50").fetchall()]; c.close()
    p=prices(); value=cash; out=[]
    for x in ps:
        m=p[x["symbol"]]; v=x["quantity"]*m; pnl=x["quantity"]*(m-x["avg_price"]); value+=v
        out.append({**x,"market_price":m,"value":v,"pnl":pnl})
    return {"cash":cash,"portfolio_value":value,"pnl":value-100000,"positions":out,"orders":os}

@app.post("/api/funds")
def funds(req:Funds):
    c=db(); c.execute("UPDATE wallet SET usdt=usdt+? WHERE id=1",(req.amount,)); c.commit()
    cash=c.execute("SELECT usdt FROM wallet WHERE id=1").fetchone()["usdt"]; c.close()
    return {"cash":cash}

@app.post("/api/reset")
def reset():
    c=db(); c.execute("UPDATE wallet SET usdt=100000 WHERE id=1"); c.execute("DELETE FROM positions"); c.execute("DELETE FROM orders"); c.commit(); c.close()
    return {"cash":100000}

@app.post("/api/orders")
def place(req:Order):
    s=req.symbol.upper(); side=req.side.upper(); typ=req.order_type.upper()
    if s not in COIN_IDS: raise HTTPException(400,"Unsupported symbol")
    if side not in {"BUY","SELL"}: raise HTTPException(400,"Side must be BUY or SELL")
    if typ not in {"MARKET","LIMIT"}: raise HTTPException(400,"Type must be MARKET or LIMIT")
    if typ=="LIMIT" and req.price is None: raise HTTPException(400,"Limit price required")
    market=prices()[s]; execution=market if typ=="MARKET" else req.price
    status="FILLED" if typ=="MARKET" else ("FILLED" if (side=="BUY" and execution>=market) or (side=="SELL" and execution<=market) else "OPEN")
    c=db(); cash=c.execute("SELECT usdt FROM wallet WHERE id=1").fetchone()["usdt"]; cost=req.quantity*execution
    if status=="FILLED":
        if side=="BUY":
            if cash<cost: c.close(); raise HTTPException(400,"Insufficient virtual USDT")
            c.execute("UPDATE wallet SET usdt=usdt-? WHERE id=1",(cost,))
            old=c.execute("SELECT * FROM positions WHERE symbol=?",(s,)).fetchone()
            if old:
                nq=old["quantity"]+req.quantity; avg=(old["quantity"]*old["avg_price"]+cost)/nq
                c.execute("UPDATE positions SET quantity=?,avg_price=? WHERE symbol=?",(nq,avg,s))
            else: c.execute("INSERT INTO positions VALUES(?,?,?)",(s,req.quantity,execution))
        else:
            old=c.execute("SELECT * FROM positions WHERE symbol=?",(s,)).fetchone()
            if not old or old["quantity"]<req.quantity: c.close(); raise HTTPException(400,"Insufficient virtual position")
            c.execute("UPDATE wallet SET usdt=usdt+? WHERE id=1",(cost,))
            rem=old["quantity"]-req.quantity
            if rem==0: c.execute("DELETE FROM positions WHERE symbol=?",(s,))
            else: c.execute("UPDATE positions SET quantity=? WHERE symbol=?",(rem,s))
    oid="PAPER-"+uuid.uuid4().hex[:8].upper()
    c.execute("INSERT INTO orders VALUES(?,?,?,?,?,?,?,?)",(oid,s,side,typ,req.quantity,execution,status,datetime.now(timezone.utc).isoformat()))
    c.commit(); c.close()
    return {"order":{"id":oid,"symbol":s,"side":side,"order_type":typ,"quantity":req.quantity,"price":execution,"status":status}}
