# Configuration Reference

This document explains every configuration parameter in the bot.

## Strategy Parameters

### STINK_BID_PRICE (default: 0.03)
The default limit price for passive buy orders. 
- **Lower** = More aggressive, higher fill rate, but lower margins
- **Higher** = More conservative, lower fill rate, but better risk/reward
- **Typical range**: 0.01 - 0.10
- **Tip**: Start at 0.03 and adjust based on order book depth

### MIN_SPREAD_THRESHOLD (default: 0.05)
Minimum bid-ask spread required to place an order.
- Only trades when spread ≥ this value
- **Lower** = Trade more often (but slippage risk increases)
- **Higher** = Trade only in wide spreads (fewer opportunities)
- **Typical range**: 0.02 - 0.15
- **Formula**: spread = best_ask - best_bid

### MOMENTUM_LOOKBACK_SECONDS (default: 60)
Time window for price momentum calculation.
- Checks if price moved > MOMENTUM_THRESHOLD in this window
- **Longer** = Smoother but slower to react to reversals
- **Shorter** = More reactive but noisier
- **Typical range**: 30 - 300 seconds

### MOMENTUM_THRESHOLD (default: 0.02)
Maximum acceptable price movement to place a stink bid.
- Only trades if mid-price moved < 2% in lookback window
- Avoids trading during strong momentum
- **Lower** = Only trade during calm periods (fewer opportunities)
- **Higher** = Trade during more volatility
- **Typical range**: 0.01 - 0.05

## Exit Parameters

### PROFIT_TARGET_SPREAD (default: 0.02)
Target profit per order (in cents above entry).
- Take-profit sell placed at: entry_price + PROFIT_TARGET_SPREAD
- **Lower** = Easier to fill but lower margin
- **Higher** = Better margin but harder to fill
- **Must respect**: Tick size ($0.01) and exchange rules
- **Formula**: sell_price = buy_price + profit_target

### TIME_STOP_SECONDS (default: 120)
Maximum time to hold a position (in seconds).
- If order not filled within this time, cancel and replace
- **Shorter** = More frequent rebalancing, higher fees
- **Longer** = More holding risk, but simpler execution
- **Typical range**: 60 - 300 seconds

### FINAL_SECONDS_BEFORE_SETTLEMENT (default: 30)
Force close all positions this many seconds before market resolution.
- Avoids resolution risk in final moments
- **Higher** = Safer but miss potential last-second fills
- **Lower** = More aggressive, higher resolution risk
- **Typical range**: 10 - 60 seconds

## Risk Control Parameters

### MAX_DAILY_LOSS_USD (default: 500.0)
Stop all trading if daily realized loss exceeds this amount.
- Bot enters emergency mode after hitting limit
- Resets daily at UTC midnight
- **Set based on**: Account size, risk tolerance
- **Typical range**: 50 - 1000 USD
- **Formula**: daily_pnl = sum of all realized fills that day

### MAX_OPEN_EXPOSURE_USD (default: 2000.0)
Maximum total USD exposure across all open positions.
- Position size = share_size × share_price
- **Lower** = More conservative, reduced drawdown risk
- **Higher** = More capital deployment, higher returns potential
- **Should be < account_balance**
- **Typical range**: 500 - 5000 USD

### MAX_ORDERS_PER_MARKET (default: 2)
Maximum number of open buy orders per market.
- Prevents over-concentration in single market
- **Lower** = Less capital at risk per market
- **Higher** = More aggressive market participation
- **Typical range**: 1 - 5

### CONSECUTIVE_LOSS_LIMIT (default: 3)
Trigger cooldown after this many consecutive losing trades.
- Stops bot from revenge trading
- **Lower** = More aggressive cooldown (fewer trades)
- **Higher** = More tolerant of variance
- **Typical range**: 2 - 5

### COOLDOWN_SECONDS (default: 300)
How long to stop trading after hitting consecutive loss limit.
- Prevents overtrading during unfavorable conditions
- **Shorter** = Resume trading sooner
- **Longer** = Safer but miss opportunities
- **Typical range**: 60 - 1800 seconds

## Market Discovery

### REFRESH_MARKETS_INTERVAL (default: 300)
How often to refresh the list of available markets (in seconds).
- Polymarket adds new 15-min contracts continuously
- **Shorter** = Always use latest markets (more API calls)
- **Longer** = Stable market list (fewer API calls)
- **Typical range**: 60 - 600 seconds
- **Note**: 15-min contracts only last 15 minutes

### TARGET_MARKETS (default: ["BTC", "15-minute"])
Search terms for market discovery.
- Only trades markets containing ALL these strings (case-insensitive)
- Modify to trade different assets or timeframes
- **Example**: ["BTC", "up", "down"] - all BTC up/down markets
- **Example**: ["ETH"] - all Ethereum markets

## Network & API

### WEBSOCKET_TIMEOUT (default: 30)
WebSocket connection timeout (seconds).
- Currently not used (REST polling fallback in place)
- For future WebSocket implementation
- **Typical range**: 10 - 60 seconds

### REST_POLL_INTERVAL (default: 5)
How often to check order status and market conditions (seconds).
- Increases API call volume, better for fast-moving markets
- Decreases API volume, reduces cost
- **Lower** = Faster order fills, higher API volume
- **Higher** = Slower fills, lower API volume
- **Typical range**: 1 - 10 seconds
- **Note**: Polymarket has rate limits (~100 req/sec)

### REQUEST_TIMEOUT (default: 10)
HTTP request timeout (seconds).
- Timeouts longer requests to prevent hanging
- **Typical range**: 5 - 30 seconds

## Example Configurations

### Conservative (Low Risk)
```python
STINK_BID_PRICE = 0.05              # Less aggressive
MIN_SPREAD_THRESHOLD = 0.10         # Only wide spreads
MOMENTUM_THRESHOLD = 0.01           # Very calm only
PROFIT_TARGET_SPREAD = 0.03         # Higher margin
TIME_STOP_SECONDS = 300             # Hold longer
MAX_DAILY_LOSS_USD = 200.0          # Tight loss control
MAX_OPEN_EXPOSURE_USD = 1000.0      # Lower exposure
COOLDOWN_SECONDS = 600              # Longer cooldown
```

### Moderate (Balanced)
```python
STINK_BID_PRICE = 0.03              # Standard
MIN_SPREAD_THRESHOLD = 0.05         # Mid-range spread
MOMENTUM_THRESHOLD = 0.02           # Normal filter
PROFIT_TARGET_SPREAD = 0.02         # Standard margin
TIME_STOP_SECONDS = 120             # Standard hold
MAX_DAILY_LOSS_USD = 500.0          # Moderate loss control
MAX_OPEN_EXPOSURE_USD = 2000.0      # Standard exposure
COOLDOWN_SECONDS = 300              # Normal cooldown
```

### Aggressive (High Risk)
```python
STINK_BID_PRICE = 0.01              # Very aggressive
MIN_SPREAD_THRESHOLD = 0.02         # Tight spreads OK
MOMENTUM_THRESHOLD = 0.03           # More volatility OK
PROFIT_TARGET_SPREAD = 0.01         # Tight margin
TIME_STOP_SECONDS = 60              # Quick exits
MAX_DAILY_LOSS_USD = 1000.0         # Higher loss tolerance
MAX_OPEN_EXPOSURE_USD = 5000.0      # High exposure
COOLDOWN_SECONDS = 120              # Quick recovery
```

## Performance Tuning

### To Increase Trade Frequency
- Decrease `MIN_SPREAD_THRESHOLD`
- Decrease `MOMENTUM_THRESHOLD`
- Increase `MAX_ORDERS_PER_MARKET`
- Decrease `REST_POLL_INTERVAL`

### To Reduce Losses
- Increase `STINK_BID_PRICE`
- Decrease `MAX_DAILY_LOSS_USD`
- Increase `PROFIT_TARGET_SPREAD`
- Increase `COOLDOWN_SECONDS`

### To Improve Fill Rates
- Decrease `STINK_BID_PRICE`
- Increase `TIME_STOP_SECONDS`
- Increase `REST_POLL_INTERVAL` (more frequent checks)

### To Reduce API Load
- Increase `REST_POLL_INTERVAL`
- Increase `REFRESH_MARKETS_INTERVAL`
- Decrease `MAX_ORDERS_PER_MARKET`

## Testing Configuration

```python
# Safe testing setup
MAX_DAILY_LOSS_USD = 50.0           # Stop after $50 loss
MAX_OPEN_EXPOSURE_USD = 100.0       # Max $100 open
STINK_BID_PRICE = 0.05              # Conservative bids
MIN_SPREAD_THRESHOLD = 0.10         # Wide spreads only
REST_POLL_INTERVAL = 2              # Check every 2 sec
MAX_ORDERS_PER_MARKET = 1           # One bid per market
```

## Environment-Based Configuration

For different environments, override Config in StinkBot.py:

```python
# In StinkBot.py, before run():
if os.getenv("BOT_ENVIRONMENT") == "production":
    Config.MAX_DAILY_LOSS_USD = 1000.0
    Config.MAX_OPEN_EXPOSURE_USD = 5000.0
elif os.getenv("BOT_ENVIRONMENT") == "testing":
    Config.MAX_DAILY_LOSS_USD = 50.0
    Config.MAX_OPEN_EXPOSURE_USD = 100.0
```

## Monitoring Configuration

To enable more detailed logging:

```python
Config.LOG_LEVEL = logging.DEBUG    # Print everything
# Now stinkbot.log will contain debug messages
# Useful for troubleshooting but generates many logs
```

---

**Note**: After changing any config, restart the bot for changes to take effect.
