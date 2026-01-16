# POLYMARKET STINK BOT - COMPLETE IMPLEMENTATION

## 🚀 READY TO DEPLOY

A complete, production-ready **LIVE Polymarket trading bot** that places real orders using a stink-bid / liquidity capture strategy on 15-minute BTC Up/Down markets.

---

## 📦 What You Get

### Main Bot
- **StinkBot.py** (796 lines) - Complete, runnable bot with:
  - Real order placement on Polymarket
  - Automatic market discovery (15-min BTC markets)
  - Smart entry logic (spread/momentum filters)
  - Automated take-profit exits with time stops
  - Risk controls (daily loss, position limits, etc.)
  - CSV logging of all trades
  - WebSocket-ready architecture
  - Graceful shutdown handling

### Documentation (4 comprehensive guides)
1. **QUICKSTART.md** - 5-minute setup guide
2. **README.md** - Full feature documentation
3. **CONFIGURATION.md** - Every config parameter explained
4. **DEPLOYMENT_CHECKLIST.md** - Pre-launch verification

### Setup Files
- **requirements.txt** - Python dependencies
- **.env.example** - Environment variable template

---

## 🎯 Core Features

✅ **LIVE ORDERS** - Real placements, no paper trading  
✅ **Market Discovery** - Auto-finds active 15-min BTC markets  
✅ **Smart Entry** - Passive limit orders with filters  
✅ **Auto Exit** - Take-profit targets + time stops  
✅ **Risk Controls** - Daily loss limits, position sizing, order throttling  
✅ **Comprehensive Logging** - CSV + console + file logs  
✅ **Authentication** - All secrets from environment (no hardcoding)  
✅ **Graceful Shutdown** - Handles disconnects and interrupts  

---

## ⚡ Quick Start

### 1. Install
```bash
pip install -r requirements.txt
```

### 2. Configure
Copy `.env.example` to `.env` and fill in your credentials:
```
PRIVATE_KEY=0x...
POLY_API_KEY=...
POLY_API_SECRET=...
POLY_API_PASSPHRASE=...
SIGNATURE_TYPE=0
FUNDER_ADDRESS=0x...
```

### 3. Run
```bash
python StinkBot.py
```

### 4. Monitor
- Console: Real-time status updates
- bot_trades.csv: Trade log
- stinkbot.log: Debug log

---

## 📋 How It Works

```
┌─ Discover Markets (Gamma API)
│  └─ Find active 15-min BTC Up/Down contracts
│
├─ Fetch Order Books (CLOB API)
│  └─ Get bid/ask/spread for each token
│
├─ Check Entry Conditions
│  ├─ Spread ≥ threshold?
│  ├─ Momentum low?
│  ├─ Risk limits OK?
│  └─ Not near settlement?
│
├─ Place Stink Bid (LIMIT BUY)
│  └─ At ~$0.03 or configured price
│
├─ Poll Order Status
│  └─ Check fills and manage exits
│
├─ On Fill: Place Take-Profit (LIMIT SELL)
│  └─ At entry + $0.02 (configurable)
│
├─ Enforce Time Stops
│  └─ Cancel/replace if no fill after 120s
│
└─ Force Exit Before Settlement
   └─ Close all positions 30s before resolution
```

---

## 🛡️ Risk Controls

| Control | Default | Purpose |
|---------|---------|---------|
| MAX_DAILY_LOSS_USD | $500 | Stop trading after daily loss |
| MAX_OPEN_EXPOSURE_USD | $2000 | Max concurrent position size |
| MAX_ORDERS_PER_MARKET | 2 | Prevent over-concentration |
| TIME_STOP_SECONDS | 120 | Force exit after 2 minutes |
| CONSECUTIVE_LOSS_LIMIT | 3 | Cooldown after 3 losses |
| MIN_SPREAD_THRESHOLD | $0.05 | Only trade wide spreads |
| MOMENTUM_THRESHOLD | 2% | Avoid strong trends |

**All configurable** in the `Config` class.

---

## 📊 Output Files

### bot_trades.csv
```
timestamp,event_type,order_id,side,price,size,token_id
2026-01-16T12:34:56,ORDER_PLACED,0x1a2b...,BUY,0.03,1.0,0xabc...
2026-01-16T12:34:58,ORDER_FILLED,0x1a2b...,BUY,0.03,1.0,0xabc...
2026-01-16T12:34:59,TAKE_PROFIT_PLACED,0x2c3d...,SELL,0.05,1.0,0xabc...
```

### Console Status
```
[STATUS] Realized=$42.50 | Open=2 | Filled=5 | Daily=$42.50 | Cooldown=False
```

### stinkbot.log
```
2026-01-16 12:34:56 [INFO] ✓ ClobClient initialized (signature_type=0, funder=0x1234...)
2026-01-16 12:34:57 [INFO] Refreshed 5 markets
2026-01-16 12:34:58 [INFO] [BID] Market=BTC Up (15-min) Token=0xabc... Price=$0.03 Size=1.0
```

---

## 🔐 Authentication

The bot reads **all secrets from environment variables** - never hardcoded:

```python
PRIVATE_KEY           # Your Ethereum private key
POLY_API_KEY         # Polymarket API key
POLY_API_SECRET      # Polymarket API secret
POLY_API_PASSPHRASE  # Polymarket API passphrase
SIGNATURE_TYPE       # 0=EOA, 1=POLY_PROXY, 2=GNOSIS_SAFE
FUNDER_ADDRESS       # Your wallet address
POLYGON_RPC          # Optional RPC endpoint
```

Bot **fails fast** if any variable is missing.

---

## 📖 Documentation Map

| Document | Purpose | Read If... |
|----------|---------|------------|
| **QUICKSTART.md** | 5-minute setup | Setting up for first time |
| **README.md** | Full documentation | Want comprehensive overview |
| **CONFIGURATION.md** | Config parameter reference | Tuning strategy parameters |
| **DEPLOYMENT_CHECKLIST.md** | Pre-launch verification | Ready to go live |
| **IMPLEMENTATION.md** | Architecture & design | Want to understand internals |

---

## ⚠️ CRITICAL WARNINGS

This bot places **REAL orders with REAL money** on Polymarket.

**Understand these risks:**
1. **Adverse Selection** - Stink bids succeed when sentiment turns against you
2. **Slippage** - Price moves between check and execution
3. **Resolution Risk** - Markets resolve against you; losses are real
4. **Smart Contract Risk** - Exploits or bugs could lose funds
5. **API Changes** - Polymarket may modify or disable endpoints
6. **Regulatory Risk** - Prediction market regulations are evolving

**Only run with money you can afford to lose.**

---

## 🧪 Testing Strategy

### Step 1: Dry Run (30 mins)
Comment out order placement, verify market discovery and logic work.

### Step 2: Paper Trading (1 hour)
Set MAX_DAILY_LOSS=$50, MAX_EXPOSURE=$100. Run with real orders but small size.

### Step 3: Review
Check bot_trades.csv to verify all logic is working correctly.

### Step 4: Scale
Only after seeing consistent profitable fills, increase size gradually.

---

## 🔧 Customization Examples

### Change Entry Strategy
Edit `should_place_stink_bid()`:
```python
def should_place_stink_bid(...):
    # Add your sentiment filter
    # Add momentum check
    # Add custom risk logic
```

### Change Bid Price
Edit `calculate_stink_bid_price()`:
```python
def calculate_stink_bid_price(market: Market) -> float:
    # Implement adaptive pricing
    # Dynamic based on spread/depth
```

### Change Exit Logic
Edit `place_take_profit_sell()`:
```python
# Implement custom take-profit calculation
```

### Trade Different Markets
Edit Config:
```python
TARGET_MARKETS = ["ETH", "1-hour"]  # 1-hour ETH markets
```

---

## 📈 Performance Tuning

### More Aggressive
- Lower `STINK_BID_PRICE` (e.g., 0.01)
- Lower `MIN_SPREAD_THRESHOLD` (e.g., 0.02)
- Increase `MAX_ORDERS_PER_MARKET`

### More Conservative
- Increase `STINK_BID_PRICE` (e.g., 0.05)
- Increase `MIN_SPREAD_THRESHOLD` (e.g., 0.10)
- Lower `MAX_OPEN_EXPOSURE_USD`

### Faster Exits
- Lower `TIME_STOP_SECONDS` (e.g., 60)
- Increase `PROFIT_TARGET_SPREAD` (e.g., 0.03)

---

## 🚀 Deployment Options

### Local Machine
```bash
python StinkBot.py
```

### Docker
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY StinkBot.py .
CMD ["python", "StinkBot.py"]
```

### Linux Systemd Service
```ini
[Service]
ExecStart=/usr/bin/python3 StinkBot.py
Restart=on-failure
EnvironmentFile=/home/bot/.env
```

### AWS Lambda / Cloud Functions
Modify `main_loop()` to run single iteration, deploy as scheduled function.

---

## 🐛 Troubleshooting

| Problem | Solution |
|---------|----------|
| "FATAL: Environment variable not set" | Check all 7 env vars are exported |
| "Failed to initialize ClobClient" | Verify private key and API credentials |
| "Discovered 0 markets" | Check Polymarket has active 15-min markets |
| "Orders not filling" | Increase STINK_BID_PRICE, check market spread |
| "Many stale orders" | Increase TIME_STOP_SECONDS to give more time |
| Bot crashes | Check stinkbot.log for error details |

See **DEPLOYMENT_CHECKLIST.md** for comprehensive troubleshooting.

---

## 📞 Getting Help

1. **Check documentation**: Read README.md and QUICKSTART.md
2. **Review logs**: `tail -50 stinkbot.log`
3. **Analyze trades**: Check bot_trades.csv for patterns
4. **Increase verbosity**: Set `LOG_LEVEL = logging.DEBUG`
5. **Test slowly**: Run in dry-run mode first

---

## 🎓 Learning Resources

**Understanding Prediction Markets:**
- https://polymarket.com (explore active markets)
- https://gamma-api.polymarket.com/docs (Polymarket Gamma API docs)

**Stink Bid Strategy:**
- Passive limit orders to capture spreads
- Avoid aggressive pricing that gets picked off
- Focus on liquidity-driven, not directional, returns

**Trading Bot Development:**
- Error handling and retries
- Async order management
- Risk management and position sizing
- Logging and monitoring

---

## 📋 File Checklist

- [x] StinkBot.py (796 lines, complete implementation)
- [x] requirements.txt (py-clob-client, requests, websockets)
- [x] .env.example (credentials template)
- [x] QUICKSTART.md (5-minute setup)
- [x] README.md (full documentation)
- [x] CONFIGURATION.md (config reference)
- [x] DEPLOYMENT_CHECKLIST.md (pre-launch checklist)
- [x] IMPLEMENTATION.md (architecture guide)
- [x] This file (index & summary)

---

## 🎯 Next Steps

1. **Read QUICKSTART.md** (5 minutes)
2. **Set up environment variables** (5 minutes)
3. **Run dry-run mode** (30 minutes)
4. **Review bot_trades.csv** (10 minutes)
5. **Deploy with real capital** (start small!)

---

## 📝 Final Checklist

Before you run this:
- [ ] Read all ⚠️ WARNING sections
- [ ] Understand the risks (adverse selection, slippage, etc.)
- [ ] Have backup of private key
- [ ] Test with $50-100 first
- [ ] Monitor first hour closely
- [ ] Review bot_trades.csv daily
- [ ] Only scale after consistent profits

---

## 📞 Support

For issues:
1. Check DEPLOYMENT_CHECKLIST.md for troubleshooting
2. Review bot_trades.csv and stinkbot.log
3. Verify all environment variables
4. Test in dry-run mode
5. Check Polymarket is functioning (visit website)

---

## 📄 License

Provided as-is for educational and experimental use.  
Use at your own risk. No guarantees or warranties.

---

## 🏁 Summary

You now have a **complete, production-ready Polymarket trading bot** that:

✅ Places real orders on Polymarket  
✅ Auto-discovers 15-minute BTC markets  
✅ Implements stink-bid entry strategy  
✅ Automated exits with time stops  
✅ Comprehensive risk controls  
✅ Full logging and monitoring  
✅ No hardcoded secrets  
✅ Ready to deploy  

**Start small, monitor closely, scale gradually.**

Good luck! 🚀

---

**Created**: January 16, 2026  
**Status**: COMPLETE  
**Python Version**: 3.9+  
**API**: py-clob-client 0.4.0+  
