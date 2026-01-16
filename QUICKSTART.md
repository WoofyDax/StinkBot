# Quick Start Guide - Polymarket Stink Bot

## 5-Minute Setup

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Get Your Credentials

**For your Ethereum private key:**
- Export from MetaMask: Settings → Account → Export private key
- Or use your favorite wallet's export function
- **⚠️ NEVER share this with anyone**

**For Polymarket API credentials:**
1. Go to https://polymarket.com
2. Sign in with your wallet
3. Click Account/Settings
4. Request API key access
5. You'll receive KEY, SECRET, PASSPHRASE

### Step 3: Set Environment Variables

**PowerShell (Windows):**
```powershell
$env:PRIVATE_KEY="0xyourprivatekey..."
$env:POLY_API_KEY="your-key"
$env:POLY_API_SECRET="your-secret"
$env:POLY_API_PASSPHRASE="your-passphrase"
$env:SIGNATURE_TYPE="0"
$env:FUNDER_ADDRESS="0xyourwalletaddress..."
```

**Linux/macOS:**
```bash
export PRIVATE_KEY="0xyourprivatekey..."
export POLY_API_KEY="your-key"
export POLY_API_SECRET="your-secret"
export POLY_API_PASSPHRASE="your-passphrase"
export SIGNATURE_TYPE="0"
export FUNDER_ADDRESS="0xyourwalletaddress..."
```

**Or create `.env` file (easier):**
```bash
cp .env.example .env
# Edit .env with your actual values
```

### Step 4: Run the Bot

```bash
python StinkBot.py
```

You should see:
```
2026-01-16 12:00:00 [INFO] ======================================================================
2026-01-16 12:00:00 [INFO] POLYMARKET STINK BID BOT
2026-01-16 12:00:00 [INFO] ======================================================================
2026-01-16 12:00:00 [INFO] ⚠️  WARNING: This bot places REAL orders on Polymarket.
2026-01-16 12:00:00 [INFO] ✓ All required auth variables loaded.
2026-01-16 12:00:00 [INFO] ✓ ClobClient initialized (signature_type=0, funder=0x1234...)
2026-01-16 12:00:00 [INFO] Starting Polymarket Stink Bid Bot...
2026-01-16 12:00:05 [INFO] Refreshed 5 markets
```

### Step 5: Monitor Output

The bot logs to three places:
1. **Console** - Real-time status updates
2. **bot_trades.csv** - Trade log (open with Excel)
3. **stinkbot.log** - Detailed operation log

## Testing Safely

### Test with Small Amounts
1. Deposit $50-100 into Polymarket on Polygon
2. Run bot with `MAX_DAILY_LOSS_USD = 50` (in Config)
3. Watch it for an hour before letting it run unattended
4. Review bot_trades.csv to verify behavior

### Dry-Run (No Orders)
To test without placing orders:
1. Comment out `place_stink_bid()` and `place_take_profit_sell()` calls
2. Run the bot to verify market discovery and logic work
3. Check console output and CSV logs

## First Trade Checklist

- [ ] Private key is correct (starts with 0x, 64 chars)
- [ ] Polymarket API credentials are valid
- [ ] FUNDER_ADDRESS matches your wallet
- [ ] Have USDC balance on Polygon network
- [ ] Read and understand all ⚠️ warnings in README
- [ ] Tested with small amount ($50 or less)
- [ ] Reviewed bot_trades.csv for correct behavior
- [ ] Set MAX_DAILY_LOSS_USD to amount you can afford
- [ ] Set MAX_OPEN_EXPOSURE_USD conservatively

## Example Trades

### Successful Stink Bid Cycle
```
12:34:56 [BID] Price=$0.03 Size=1.0 → OrderID=0x1a2b...
12:34:58 [FILL] Order filled at $0.03
12:34:59 [SELL] Take-profit placed at $0.05
12:35:10 [FILL] Sell order filled at $0.05
12:35:10 [STATUS] Realized=+$0.02
```

### Stink Bid That Expired
```
12:34:56 [BID] Price=$0.03 Size=1.0 → OrderID=0x1a2b...
12:40:00 [TIME_STOP] Cancelling stale order (age=300s)
12:40:01 [CANCEL] Order cancelled
```

## Common Issues

### Bot won't start: "FATAL: Environment variable 'PRIVATE_KEY' not set"
**Solution:** You haven't set the environment variables yet. See Step 3 above.

### "Failed to discover markets" errors
**Solution:** This is normal if there are no 15-min BTC markets active. Bot will retry.

### Orders placed but not filling
**Issue:** Your stink bid is too low or conditions aren't met
**Solution:** 
- Check bid-ask spread on Polymarket website
- Increase STINK_BID_PRICE to match market conditions
- Lower MIN_SPREAD_THRESHOLD to trade more often

### "Max daily loss limit hit"
**Your daily loss exceeded MAX_DAILY_LOSS_USD**
**Solution:**
- Bot will stop trading
- Check bot_trades.csv to see what went wrong
- Reset MAX_DAILY_LOSS_USD when you're ready to trade again

## Monitoring

### Check bot_trades.csv
```bash
# Windows: open directly
start bot_trades.csv

# macOS: open with Numbers/Excel
open bot_trades.csv

# Linux: view in terminal
tail -20 bot_trades.csv
```

### Check stinkbot.log
```bash
tail -50 stinkbot.log
```

### Watch for these patterns in bot_trades.csv:
✅ Good: Orders fill, immediately get take-profit, exit at profit  
⚠️ Caution: Orders expire/cancel (stink bid may be too low)  
❌ Bad: Many losses in a row (strategy not working for current market)

## Next Steps

1. **Start Small**: Trade with $50-100 until you're confident
2. **Monitor Daily**: Review bot_trades.csv each day
3. **Adjust Strategy**: Modify Config parameters based on results
4. **Add Features**: Integrate sentiment filters, better momentum detection
5. **Scale Up**: Gradually increase MAX_OPEN_EXPOSURE_USD

## Emergency Stop

To stop the bot immediately:
- **Press Ctrl+C** in the terminal
- Bot will log remaining positions and gracefully shut down

To disable entirely without running:
- Set `EMERGENCY_STOP=1` in environment (feature for advanced use)

## Need Help?

1. Check README.md for detailed documentation
2. Review bot_trades.csv to understand what happened
3. Increase LOG_LEVEL to DEBUG in Config for more verbose output
4. Test with print statements before deploying

---

**Remember:** This is REAL money. Start small and understand the risks!
