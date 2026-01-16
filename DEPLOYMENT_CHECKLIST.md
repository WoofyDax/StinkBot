# DEPLOYMENT CHECKLIST - Polymarket Stink Bot

## Pre-Launch Verification

### 1. Environment Setup
- [ ] Python 3.9+ installed (`python --version`)
- [ ] All dependencies installed (`pip install -r requirements.txt`)
- [ ] `.env` file created from `.env.example`
- [ ] All 7 environment variables set:
  - [ ] `PRIVATE_KEY` (0x... format, 66 characters)
  - [ ] `POLY_API_KEY` (alphanumeric)
  - [ ] `POLY_API_SECRET` (alphanumeric)
  - [ ] `POLY_API_PASSPHRASE` (alphanumeric)
  - [ ] `SIGNATURE_TYPE` (0, 1, or 2)
  - [ ] `FUNDER_ADDRESS` (0x... format, 42 characters)
  - [ ] `POLYGON_RPC` (https:// URL)

### 2. Credentials Verification
- [ ] Private key is VALID Ethereum key (test with wallet import)
- [ ] Polymarket API credentials are ACTIVE (test with manual API call)
- [ ] FUNDER_ADDRESS matches your account wallet
- [ ] Wallet has USDC balance on Polygon network (at least $100)
- [ ] Private key has sufficient balance for gas fees (0.1 MATIC minimum)

### 3. Code Review
- [ ] Read entire README.md
- [ ] Read QUICKSTART.md
- [ ] Reviewed all config parameters in CONFIGURATION.md
- [ ] Understand the order flow in IMPLEMENTATION.md
- [ ] Read all ⚠️ WARNING sections

### 4. Configuration Review
Edit Config class in StinkBot.py to match your risk tolerance:
- [ ] `STINK_BID_PRICE` - Set to appropriate bid level
- [ ] `MIN_SPREAD_THRESHOLD` - Trade frequency control
- [ ] `PROFIT_TARGET_SPREAD` - Exit margin
- [ ] `TIME_STOP_SECONDS` - Hold time limit
- [ ] `MAX_DAILY_LOSS_USD` - **Critical**: Set to amount you can afford
- [ ] `MAX_OPEN_EXPOSURE_USD` - Position sizing limit
- [ ] `MAX_ORDERS_PER_MARKET` - Market concentration control

### 5. Testing Phase
- [ ] Bot runs without errors: `python StinkBot.py` (Ctrl+C to stop)
- [ ] Market discovery works (see "Discovered X markets" in logs)
- [ ] Order book fetching works (see "OrderBook" logs)
- [ ] bot_trades.csv is created and written to
- [ ] stinkbot.log is created with proper timestamps
- [ ] Console shows status updates every 30 seconds

### 6. Dry-Run (Recommended - 30 mins)
- [ ] Run bot for 30 minutes WITHOUT placing real orders (comment out `place_stink_bid` calls)
- [ ] Verify market discovery is working
- [ ] Verify order book updates correctly
- [ ] Verify CSV logging format is correct
- [ ] Check that PnL calculations are correct

### 7. Paper Trading Simulation (Recommended - 1 hour)
- [ ] Create small test account with $50-100
- [ ] Set `MAX_DAILY_LOSS_USD = 50` and `MAX_OPEN_EXPOSURE_USD = 100`
- [ ] Run bot for 1 full hour
- [ ] Review bot_trades.csv for all events
- [ ] Verify orders are placed at correct prices
- [ ] Verify take-profit orders trigger
- [ ] Verify exits happen correctly
- [ ] Check stinkbot.log for any errors

### 8. Risk Management Confirmation
- [ ] Daily loss limit is set conservatively
- [ ] Position sizing won't cause margin call
- [ ] Wallet has enough USDC for intended trades
- [ ] POLYGON_RPC endpoint is reliable
- [ ] Know your cooldown procedures
- [ ] Understand when bot will stop trading

### 9. Monitoring Setup (Before Production)
- [ ] Know how to watch bot_trades.csv for issues
- [ ] Know how to read stinkbot.log
- [ ] Understand console status output
- [ ] Set up file monitoring (tail -f stinkbot.log)
- [ ] Plan daily review routine for CSV

### 10. Emergency Procedures
- [ ] Know how to stop bot gracefully (Ctrl+C)
- [ ] Know how to cancel all orders manually (Polymarket UI)
- [ ] Know how to force-exit position (Place SELL order manually)
- [ ] Have Polymarket UI open during first runs
- [ ] Have wallet app available to check balance

## First Run Procedures

### Minute 0-5: Startup
```
python StinkBot.py
```
You should see:
```
[INFO] POLYMARKET STINK BID BOT
[INFO] ✓ All required auth variables loaded.
[INFO] ✓ ClobClient initialized (...)
[INFO] Starting Polymarket Stink Bid Bot...
[INFO] Refreshed X markets
```

### Minute 5-15: Initial Market Scan
- Verify "Refreshed X markets" message (should be > 0)
- Monitor for "ORDER_PLACED" messages
- Watch bot_trades.csv grow with events

### Minute 15-30: Order Monitoring
- Check if any orders placed (look for [BID] lines)
- Monitor if orders fill (look for [FILL] lines)
- Watch take-profit placement (look for [SELL] lines)
- Verify CSV is being written with all events

### Minute 30+: Steady State
- Monitor status updates every 30 seconds
- Watch realized PnL accumulate
- Check for any error messages
- Verify no orders are "stuck" for > 5 minutes

## Daily Operations

### Morning Routine
```bash
# Review yesterday's performance
tail -100 bot_trades.csv | grep "ORDER_FILLED" | wc -l
# Count fills

tail -50 stinkbot.log | grep "ERROR"
# Check for errors
```

### During Trading
- Monitor console output (watch for RED flags)
- Keep browser on Polymarket to verify orders appear
- Check status line every hour: "[STATUS] Realized=$XXX | Open=X"

### Evening Review
```bash
# Export CSV for analysis
cp bot_trades.csv bot_trades_$(date +%Y%m%d).csv

# Check PnL
tail -20 bot_trades.csv

# Verify no stale orders
tail -50 stinkbot.log | grep "TIME_STOP"
```

### Weekly Review
- Analyze realized PnL trends
- Check if strategy is profitable on current markets
- Review fill rates and rejection patterns
- Adjust Config parameters if needed

## Red Flags (When to Stop & Investigate)

🚨 Stop immediately if you see:
- [ ] "[ERROR]" messages in console
- [ ] "FATAL:" messages (bot exits)
- [ ] "Failed to initialize ClobClient"
- [ ] "OrderID=0" (indicates order submission failure)
- [ ] Many "[TIME_STOP] Cancelling stale order" messages (bids not filling)
- [ ] PnL rapidly declining (strategy not working)
- [ ] No market discovery ("Refreshed 0 markets")

When you see red flags:
1. **STOP**: Ctrl+C to stop bot
2. **INVESTIGATE**: Check stinkbot.log and bot_trades.csv
3. **ISOLATE**: Identify what went wrong
4. **FIX**: Adjust Config or environment
5. **TEST**: Run in dry-run mode to verify fix
6. **RESTART**: Resume trading with confidence

## Scaling Up (After First Week Success)

Only if you've made consistent profits for 5+ days:

1. **Increase MAX_OPEN_EXPOSURE_USD** by 50% (e.g., $2000 → $3000)
2. **Wait 3 days** to verify no adverse effects
3. **Increase MAX_DAILY_LOSS_USD** proportionally
4. **Repeat** until at target size

Example progression:
- Week 1: $100 exposure, $50 daily loss limit
- Week 2: $500 exposure, $250 daily loss limit
- Week 3: $1000 exposure, $500 daily loss limit
- Week 4: $2000 exposure, $1000 daily loss limit

## Monitoring Infrastructure (Optional)

For 24/7 operation, consider:

### Log Aggregation
```bash
# Monitor logs in real-time
tail -f stinkbot.log
```

### Alerting (if PnL drops)
```bash
# Check if you hit daily loss limit
grep "daily loss limit" stinkbot.log
```

### CSV Analytics
```bash
# Quick PnL check
awk -F',' '$2=="ORDER_FILLED" {print $1, $5, $6}' bot_trades.csv
```

### Health Checks
```bash
# Verify bot is running
pgrep -f "python StinkBot.py"
# If no output, bot crashed - check logs
```

## Downtime Procedures

### Planned Shutdown
```bash
# Graceful shutdown
Ctrl+C
# Bot will cancel orders and exit cleanly
# Wait for "Bot stopped." message
```

### Network Disconnection
- Bot will automatically retry API calls
- WebSocket fallback to REST polling
- Monitor stinkbot.log for reconnect messages

### API Outage (Polymarket Down)
- Bot will log connection errors
- Keep retrying automatically
- **Do NOT kill bot** - it will resume when API recovers

### Scheduled Maintenance
1. Backup bot_trades.csv
2. Stop bot gracefully (Ctrl+C)
3. Review yesterday's performance
4. Make any Config changes
5. Restart bot
6. Monitor first 5 minutes

## Post-Mortem Analysis

If something goes wrong:

1. **Preserve Evidence**
   ```bash
   cp stinkbot.log stinkbot_$(date +%Y%m%d_%H%M%S).log.bak
   cp bot_trades.csv bot_trades_$(date +%Y%m%d_%H%M%S).csv.bak
   ```

2. **Review Logs**
   ```bash
   grep -A5 "ERROR" stinkbot.log
   ```

3. **Check CSV for Patterns**
   ```bash
   # Find all fills
   grep "ORDER_FILLED" bot_trades.csv
   
   # Check entry prices
   awk -F',' '$3=="ORDER_PLACED" {print $1, $5}' bot_trades.csv
   ```

4. **Document Issue**
   - What happened?
   - When did it start?
   - What was the Config?
   - What was the market condition?

5. **Make Adjustment**
   - Fix Config
   - Or fix code
   - Or review strategy

6. **Test Fix**
   - Run in dry-run mode
   - Or test with small capital
   - Verify it works

7. **Resume**
   - Deploy fix
   - Monitor closely

## Disaster Recovery

If you lose your wallet/private key:
- ❌ Bot cannot function (need private key for orders)
- ❌ Any open positions must be manually closed
- ❌ No way to recover funds locked in trades

**Backup your private key!**
- Store in password manager
- Or encrypted file in separate location
- Or hardware wallet backup

## Success Metrics

After first week, check:
- ✅ More wins than losses
- ✅ Positive realized PnL
- ✅ Orders filling consistently
- ✅ No errors in logs
- ✅ No stuck orders
- ✅ CSV is complete and accurate

If all green → you're ready to scale up!

---

**FINAL REMINDER**: This places REAL orders with REAL money. 
Understand the risks. Start small. Monitor closely. Scale gradually.

You've been warned. Good luck! 🚀
