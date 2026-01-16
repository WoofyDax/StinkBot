# Polymarket Stink Bid Trading Bot

A **LIVE**, production-ready trading bot for Polymarket that places real orders using the stink-bid / liquidity capture strategy.

## ⚠️ CRITICAL WARNINGS

### Understand the Risks
1. **Adverse Selection**: Stink bids succeed when sentiment turns against you
2. **Slippage & Latency**: Order book changes between check and placement
3. **Resolution Risk**: Markets resolve against you; losses are real
4. **Smart Contract Risk**: Polygon/Polymarket contract vulnerabilities
5. **API Changes**: Polymarket may change APIs or disable endpoints
6. **Regulatory Risk**: Prediction market regulations evolving

**DO NOT run this with money you cannot afford to lose.**

## Features

✅ **Real Order Placement** - No paper trading, no mocks  
✅ **Market Discovery** - Auto-finds active 15-min BTC Up/Down markets  
✅ **Smart Entry** - Passive limit orders with spread/momentum filters  
✅ **Automated Exit** - Take-profit targets, time stops, forced final-second exits  
✅ **Risk Controls** - Daily loss limits, position sizing, order throttling  
✅ **WebSocket Ready** - Built for WebSocket with REST polling fallback  
✅ **Comprehensive Logging** - CSV trade log + console + file logs  
✅ **Graceful Shutdown** - Handles disconnects and keyboard interrupts  

## Setup

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Get Polymarket API Credentials

1. Go to https://polymarket.com
2. Connect your wallet (MetaMask, etc.)
3. Request API credentials from Polymarket dashboard
4. You'll receive:
   - `POLY_API_KEY`
   - `POLY_API_SECRET`
   - `POLY_API_PASSPHRASE`

### 3. Export Environment Variables

**On Windows (PowerShell):**
```powershell
$env:PRIVATE_KEY="0x..."                    # Your Ethereum private key
$env:POLY_API_KEY="your-api-key"
$env:POLY_API_SECRET="your-api-secret"
$env:POLY_API_PASSPHRASE="your-passphrase"
$env:SIGNATURE_TYPE="0"                     # 0=EOA, 1=POLY_PROXY, 2=GNOSIS_SAFE
$env:FUNDER_ADDRESS="0x..."                 # Your wallet address
$env:POLYGON_RPC="https://polygon-rpc.com"  # Optional, defaults to public RPC
```

**On Linux/macOS (Bash):**
```bash
export PRIVATE_KEY="0x..."
export POLY_API_KEY="your-api-key"
export POLY_API_SECRET="your-api-secret"
export POLY_API_PASSPHRASE="your-passphrase"
export SIGNATURE_TYPE="0"
export FUNDER_ADDRESS="0x..."
export POLYGON_RPC="https://polygon-rpc.com"
```

### 4. Run the Bot

```bash
python StinkBot.py
```

The bot will:
- Validate all environment variables (fail fast if any missing)
- Discover 15-minute BTC markets from Polymarket Gamma API
- Begin placing stink bids and managing positions
- Log all activity to `bot_trades.csv` and `stinkbot.log`

## Configuration

Edit the `Config` class in `StinkBot.py` to adjust:

```python
class Config:
    # Strategy
    STINK_BID_PRICE = 0.03                    # Default bid price
    MIN_SPREAD_THRESHOLD = 0.05               # Min spread to trade
    MOMENTUM_THRESHOLD = 0.02                 # Max price move to trade
    PROFIT_TARGET_SPREAD = 0.02               # Sell at entry + 2¢
    
    # Risk Controls
    MAX_DAILY_LOSS_USD = 500.0                # Stop after $500 loss
    MAX_OPEN_EXPOSURE_USD = 2000.0            # Max concurrent position
    MAX_ORDERS_PER_MARKET = 2                 # Bids per market
    CONSECUTIVE_LOSS_LIMIT = 3                # Cooldown threshold
    COOLDOWN_SECONDS = 300                    # 5 min cooldown
    
    # Timing
    TIME_STOP_SECONDS = 120                   # Exit after 2 min
    FINAL_SECONDS_BEFORE_SETTLEMENT = 30      # Force exit before final 30s
    MAX_STALE_ORDER_SECONDS = 300             # Cancel old orders
```

## Output Files

- **bot_trades.csv** - Detailed log of all orders, fills, and events
- **stinkbot.log** - Full bot operation log (debug-level)
- **Console** - Real-time status updates

## Logs

Example CSV output (bot_trades.csv):
```
timestamp,event_type,order_id,side,price,size,token_id,market_id,status,pnl,details
2026-01-16T12:34:56.123456,ORDER_PLACED,0x1a2b...,BUY,0.03,1.0,0xabc...,0xdef...,,0.00,"..."
2026-01-16T12:34:58.456789,ORDER_FILLED,0x1a2b...,BUY,0.03,1.0,0xabc...,0xdef...,,0.00,"..."
2026-01-16T12:34:59.789012,TAKE_PROFIT_PLACED,0x2c3d...,SELL,0.05,1.0,0xabc...,0xdef...,,0.00,"..."
```

Example console output:
```
[STATUS] Realized=$42.50 | Open=2 | Filled=5 | Daily=$42.50 | Cooldown=False
```

## How It Works

### 1. Market Discovery
- Polls Polymarket Gamma API for 15-minute BTC Up/Down markets
- Extracts token IDs and resolution times
- Refreshes every 5 minutes as new 15-min contracts roll

### 2. Stink Bid Entry
Places passive limit BUY orders at ~$0.03 when:
- Bid-ask spread ≥ 5¢ (configurable)
- Price momentum is low (< 2% move in 60 seconds)
- Daily loss hasn't exceeded limit
- < 30 seconds before market resolution

### 3. Automated Exit
Immediately on fill:
- Places take-profit SELL at entry + 2¢
- Time stop: cancel/replace if not filled in 120 seconds
- Final stop: force exit if < 30 seconds to resolution

### 4. Risk Management
- **Daily Loss Limit**: Stop all trading if realized loss > $500
- **Open Exposure**: Max $2000 concurrent position size
- **Order Throttling**: Max 2 bids per market
- **Consecutive Losses**: 5-minute cooldown after 3 losses
- **Order Aging**: Cancel stale orders after 5 minutes

## Order Placement Flow

```
┌─────────────────────────┐
│   Discover Markets      │  (Polymarket Gamma API)
└────────────┬────────────┘
             │
┌────────────▼────────────┐
│  Fetch Order Books      │  (CLOB API)
└────────────┬────────────┘
             │
┌────────────▼────────────────────────────┐
│ Check Entry Conditions:                 │
│ - Spread ≥ threshold?                  │
│ - Momentum low?                        │
│ - Risk limits OK?                      │
└────────────┬────────────────────────────┘
             │
       YES   │    NO
             ▼
   ┌─────────────────┐
   │ Place Stink Bid │    (CLOB API POST)
   └────────┬────────┘
            │
       ┌────▼─────────────────┐
       │ Poll Order Status    │  (REST or WebSocket)
       └────┬──────────────────┘
            │
        FILLED
            │
    ┌───────▼────────────┐
    │ Place Take-Profit  │   (CLOB API POST)
    │ SELL at +2¢        │
    └────────────────────┘
```

## API Integration

### Authentication Flow
1. Extract `PRIVATE_KEY` from environment
2. Initialize `ClobClient` with private key
3. Set API credentials (key, secret, passphrase)
4. Automatically derives user account from private key

### Polymarket APIs Used
- **Gamma API** (`https://gamma-api.polymarket.com`): Market discovery
- **CLOB API** (`https://clob.polymarket.com`): Order placement/management
- **WebSocket** (future): Real-time order book and fills

### Example: Placing an Order
```python
order_id = client.create_order(
    token_id="0xabcd...",
    price=0.03,
    size=1.0,
    side="BUY",
    order_type="LIMIT",
)
```

## Troubleshooting

### "FATAL: Environment variable 'PRIVATE_KEY' not set"
Set all required environment variables before running.

### "Failed to initialize ClobClient"
- Verify private key is valid (hex format, starts with 0x)
- Verify API credentials are correct
- Check network connectivity

### "Discovered 0 active 15-min BTC markets"
- Markets may not exist at this moment
- Check Polymarket website for active 15-min BTC markets
- Bot will retry in 5 minutes

### Orders not filling
- Stink bid may be too aggressive
- Increase `STINK_BID_PRICE` in Config
- Check bid-ask spread on Polymarket
- Verify sufficient balance in wallet

## Performance Tuning

- **More aggressive**: Lower `STINK_BID_PRICE`, widen `MIN_SPREAD_THRESHOLD`
- **More conservative**: Increase `STINK_BID_PRICE`, tighten `MIN_SPREAD_THRESHOLD`
- **Faster exits**: Lower `TIME_STOP_SECONDS`, increase `PROFIT_TARGET_SPREAD`
- **Risk reduction**: Lower `MAX_OPEN_EXPOSURE_USD`, increase `MAX_DAILY_LOSS_USD`

## Advanced: Custom Strategies

To implement a different strategy:
1. Modify `should_place_stink_bid()` logic
2. Adjust `calculate_stink_bid_price()` for different pricing
3. Change `place_take_profit_sell()` for different exits
4. Add momentum/sentiment indicators in `check_momentum()`

## Deployment

### Docker
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY StinkBot.py .
CMD ["python", "StinkBot.py"]
```

```bash
docker build -t stinkbot .
docker run --env-file .env stinkbot
```

### Systemd (Linux)
```ini
[Unit]
Description=Polymarket Stink Bot
After=network.target

[Service]
Type=simple
User=stinkbot
WorkingDirectory=/home/stinkbot/bot
ExecStart=/usr/bin/python3 /home/stinkbot/bot/StinkBot.py
Restart=on-failure
RestartSec=30
EnvironmentFile=/home/stinkbot/bot/.env

[Install]
WantedBy=multi-user.target
```

## Limits & Disclaimers

- **Not Financial Advice**: This is experimental software. Use at your own risk.
- **Polygon Network Latency**: Orders may fail due to network congestion.
- **Polymarket Limitations**: Platform may experience downtime, API changes.
- **Smart Contract Risk**: Contracts may have bugs; funds could be at risk.
- **Adverse Selection**: Stink bids are adversarial; expect losses over time.
- **No Guarantees**: Author assumes no liability for losses.

## License

Provided as-is for educational and experimental use. Use at your own risk.

---

**Last Updated**: January 2026  
**Tested With**: py-clob-client ≥ 0.4.0, Python 3.9+
