# Interview Guide

**Explain in 60 seconds:** I built a full-stack paper trading dashboard with React, FastAPI and SQLite. It uses public market prices and a local trading engine to simulate MARKET and LIMIT BUY/SELL orders. The frontend communicates with REST APIs, the backend validates requests and maintains the virtual wallet, positions and order history. I added error handling, P&L calculation and persistent SQLite storage. No real-money order is executed.

**Architecture:** React UI -> FastAPI REST API -> Trading Logic -> SQLite; market-price service supplies current public prices.

**Why React?** Component-based interactive UI.

**Why FastAPI?** Python REST backend with validation and automatic OpenAPI/Swagger docs.

**Why SQLite?** Simple persistent database without a separate DB server.

**MARKET vs LIMIT?** MARKET fills at current simulated market price. LIMIT fills only when the simulated market condition meets the requested price.

**What next?** Authentication, WebSockets, tests, PostgreSQL, Docker/CI-CD, exchange adapters and production-grade risk controls.
