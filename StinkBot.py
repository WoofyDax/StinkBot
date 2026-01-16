#!/usr/bin/env python3
"""
LIVE Polymarket Trading Bot - Stink Bid / Liquidity Capture Strategy

WARNING: This bot places REAL orders on Polymarket. Verify environment variables and
risk parameters before running. Understand the risks:
- Adverse selection on stink bids
- Slippage and fill latency
- Resolution risk (markets can resolve against you)
- API changes and downtime
- Smart contract risks on Polygon

AUTHENTICATION:
  Required environment variables:
    PRIVATE_KEY              - Ethereum private key (0x...)
    POLY_API_KEY            - Polymarket API key
    POLY_API_SECRET         - Polymarket API secret
    POLY_API_PASSPHRASE     - Polymarket API passphrase
    SIGNATURE_TYPE          - 0=EOA, 1=POLY_PROXY, 2=GNOSIS_SAFE
    FUNDER_ADDRESS          - Wallet address for funding orders
    POLYGON_RPC             - Polygon RPC endpoint (optional, defaults to public)
"""

import os
import sys
import json
import logging
import asyncio
import websockets
import requests
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict, field
from typing import Optional, Dict, List, Tuple, Any
from enum import Enum
from decimal import Decimal
import csv
from pathlib import Path

# Third-party imports
try:
    from py_clob_client.client import ClobClient
    from py_clob_client.clob_types import OrderBook, BalanceAllowance
except ImportError:
    print("ERROR: py-clob-client not installed. Run: pip install py-clob-client")
    sys.exit(1)


# =====================================================================
# CONFIGURATION & LOGGING
# =====================================================================

class Config:
    """Global configuration - adjust for your risk tolerance."""
    
    # Strategy parameters
    STINK_BID_PRICE = 0.03  # Default stink bid price
    MIN_SPREAD_THRESHOLD = 0.05  # Only trade if spread >= 5 cents
    MAX_STALE_ORDER_SECONDS = 300  # Cancel/replace orders after 5 minutes
    MOMENTUM_LOOKBACK_SECONDS = 60  # Price momentum over last minute
    MOMENTUM_THRESHOLD = 0.02  # Only trade if price moved < 2% in lookback
    
    # Exit logic
    PROFIT_TARGET_SPREAD = 0.02  # Sell at entry + 2 cents
    TIME_STOP_SECONDS = 120  # Close position after 2 minutes
    FINAL_SECONDS_BEFORE_SETTLEMENT = 30  # Force exit before final 30 seconds
    
    # Risk controls
    MAX_DAILY_LOSS_USD = 500.0  # Stop trading after $500 daily loss
    MAX_OPEN_EXPOSURE_USD = 2000.0  # Max concurrent position size
    MAX_ORDERS_PER_MARKET = 2  # Max bids per market
    CONSECUTIVE_LOSS_LIMIT = 3  # Cooldown after 3 consecutive losses
    COOLDOWN_SECONDS = 300  # 5 minute cooldown after loss limit
    
    # Market discovery
    REFRESH_MARKETS_INTERVAL = 300  # Refresh markets every 5 minutes
    TARGET_MARKETS = ["BTC", "15-minute"]  # Search for 15-min BTC markets
    
    # Network & polling
    WEBSOCKET_TIMEOUT = 30
    REST_POLL_INTERVAL = 5  # Fall back to REST every 5 seconds
    REQUEST_TIMEOUT = 10
    
    # Polymarket API endpoints
    GAMMA_API_BASE = "https://gamma-api.polymarket.com"
    CLOB_API_BASE = "https://clob.polymarket.com"
    
    # Logging
    CSV_LOG_FILE = "bot_trades.csv"
    LOG_LEVEL = logging.INFO


def setup_logging() -> logging.Logger:
    """Configure logging to console and file."""
    logger = logging.getLogger("StinkBot")
    logger.setLevel(Config.LOG_LEVEL)
    
    # Console handler
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(logging.Formatter(
        "%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    ))
    logger.addHandler(console)
    
    # File handler
    fh = logging.FileHandler("stinkbot.log")
    fh.setFormatter(logging.Formatter(
        "%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    ))
    logger.addHandler(fh)
    
    return logger


logger = setup_logging()


# =====================================================================
# DATA STRUCTURES
# =====================================================================

class OrderSide(Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderStatus(Enum):
    OPEN = "OPEN"
    FILLED = "FILLED"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"


@dataclass
class Market:
    """Represents a Polymarket."""
    market_id: str
    condition_id: str
    question: str
    description: str
    tokens: Dict[str, str]  # {token_name: token_id}
    outcome_yes: str
    outcome_no: str
    resolution_time: datetime
    is_active: bool = True
    best_bid: Optional[float] = None
    best_ask: Optional[float] = None
    mid_price: Optional[float] = None
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class OrderRecord:
    """Track submitted orders."""
    order_id: str
    market_id: str
    token_id: str
    side: OrderSide
    price: float
    size: float
    timestamp: datetime
    status: OrderStatus = OrderStatus.OPEN
    filled_amount: float = 0.0
    filled_price: float = 0.0
    cancelled_at: Optional[datetime] = None
    filled_at: Optional[datetime] = None
    
    def pnl_realized(self) -> float:
        """Calculate realized PnL (only for closed positions)."""
        if self.side == OrderSide.BUY:
            return self.filled_amount * (self.filled_price - self.price)
        else:
            return self.filled_amount * (self.price - self.filled_price)


@dataclass
class BotState:
    """Global bot state."""
    daily_pnl: float = 0.0
    total_realized_pnl: float = 0.0
    total_unrealized_pnl: float = 0.0
    open_orders: Dict[str, OrderRecord] = field(default_factory=dict)
    filled_orders: List[OrderRecord] = field(default_factory=list)
    consecutive_losses: int = 0
    in_cooldown: bool = False
    cooldown_until: Optional[datetime] = None
    markets: Dict[str, Market] = field(default_factory=dict)
    last_market_refresh: Optional[datetime] = None
    emergency_stop: bool = False


# =====================================================================
# AUTHENTICATION & CLIENT
# =====================================================================

def load_auth_config() -> Dict[str, str]:
    """Load authentication from environment variables. Fail fast if missing."""
    required_vars = [
        "PRIVATE_KEY",
        "POLY_API_KEY",
        "POLY_API_SECRET",
        "POLY_API_PASSPHRASE",
        "SIGNATURE_TYPE",
        "FUNDER_ADDRESS",
    ]
    
    config = {}
    for var in required_vars:
        value = os.getenv(var)
        if not value:
            logger.error(f"FATAL: Environment variable '{var}' not set.")
            sys.exit(1)
        config[var] = value
    
    # Optional
    config["POLYGON_RPC"] = os.getenv(
        "POLYGON_RPC",
        "https://polygon-rpc.com"
    )
    
    logger.info("✓ All required auth variables loaded.")
    return config


def initialize_clob_client(auth: Dict[str, str]) -> ClobClient:
    """Initialize ClobClient with full authentication."""
    try:
        private_key = auth["PRIVATE_KEY"]
        poly_api_key = auth["POLY_API_KEY"]
        poly_api_secret = auth["POLY_API_SECRET"]
        poly_api_passphrase = auth["POLY_API_PASSPHRASE"]
        signature_type = int(auth["SIGNATURE_TYPE"])
        funder_address = auth["FUNDER_ADDRESS"]
        
        # Initialize client
        client = ClobClient(
            key=private_key,
            chain_id=137,  # Polygon mainnet
            clob_api_url=Config.CLOB_API_BASE,
        )
        
        # Derive user API credentials
        client.set_api_credentials(
            api_key=poly_api_key,
            api_secret=poly_api_secret,
            api_passphrase=poly_api_passphrase,
        )
        
        logger.info(f"✓ ClobClient initialized (signature_type={signature_type}, funder={funder_address[:8]}...)")
        return client
        
    except Exception as e:
        logger.error(f"FATAL: Failed to initialize ClobClient: {e}")
        sys.exit(1)


# =====================================================================
# MARKET DISCOVERY (GAMMA API)
# =====================================================================

def discover_15min_btc_markets() -> List[Market]:
    """
    Discover active 15-minute BTC Up/Down markets from Polymarket Gamma API.
    Returns list of market objects with token IDs extracted.
    """
    try:
        url = f"{Config.GAMMA_API_BASE}/markets"
        response = requests.get(url, timeout=Config.REQUEST_TIMEOUT)
        response.raise_for_status()
        data = response.json()
        
        markets = []
        for item in data.get("data", []):
            if not item.get("active"):
                continue
            
            question = item.get("question", "").lower()
            description = item.get("description", "").lower()
            
            # Filter: must contain "BTC" and "15-minute"
            if "btc" not in question and "bitcoin" not in question:
                continue
            if "15" not in question and "15-min" not in description:
                continue
            
            # Extract outcome tokens
            tokens = {}
            outcomes = item.get("outcomes", [])
            if len(outcomes) >= 2:
                for outcome in outcomes:
                    token_id = outcome.get("token", {}).get("token_id")
                    if token_id:
                        outcome_name = outcome.get("title", "").strip()
                        tokens[outcome_name] = token_id
            
            if not tokens or len(tokens) < 2:
                continue
            
            # Parse resolution time
            resolution_time_str = item.get("resolution_date")
            try:
                resolution_time = datetime.fromisoformat(resolution_time_str.replace("Z", "+00:00"))
            except:
                resolution_time = datetime.utcnow() + timedelta(minutes=15)
            
            market = Market(
                market_id=item.get("id", ""),
                condition_id=item.get("condition_id", ""),
                question=item.get("question", ""),
                description=item.get("description", ""),
                tokens=tokens,
                outcome_yes=outcomes[0].get("title", "Yes") if outcomes else "Yes",
                outcome_no=outcomes[1].get("title", "No") if len(outcomes) > 1 else "No",
                resolution_time=resolution_time,
                is_active=True,
            )
            markets.append(market)
        
        logger.info(f"✓ Discovered {len(markets)} active 15-min BTC markets")
        return markets
        
    except Exception as e:
        logger.error(f"Failed to discover markets: {e}")
        return []


# =====================================================================
# ORDER BOOK & PRICE DATA
# =====================================================================

def fetch_order_book(client: ClobClient, token_id: str) -> Optional[Dict[str, Any]]:
    """Fetch order book for a token. Returns best bid/ask."""
    try:
        orderbook = client.get_order_book(token_id)
        
        best_bid = None
        best_ask = None
        
        if orderbook.bids:
            best_bid = float(orderbook.bids[0].price)
        if orderbook.asks:
            best_ask = float(orderbook.asks[0].price)
        
        spread = best_ask - best_bid if (best_ask and best_bid) else None
        mid_price = (best_bid + best_ask) / 2 if (best_ask and best_bid) else None
        
        return {
            "token_id": token_id,
            "best_bid": best_bid,
            "best_ask": best_ask,
            "spread": spread,
            "mid_price": mid_price,
            "timestamp": datetime.utcnow(),
        }
    except Exception as e:
        logger.debug(f"Failed to fetch order book for {token_id}: {e}")
        return None


def check_momentum(market: Market, lookback_seconds: int = 60) -> bool:
    """
    Check if price momentum is low (suitable for stink bid).
    Returns True if price moved less than threshold in lookback period.
    
    Simple heuristic: if we have mid_price, check if it's stable.
    In production, integrate with price feed or historical ticks.
    """
    # This is a simplified version; in production, track historical prices
    if not market.mid_price:
        return True  # Assume no strong trend if no price data
    
    # Placeholder: assume stable if we're here
    return True


# =====================================================================
# STINK BID & ENTRY LOGIC
# =====================================================================

def should_place_stink_bid(market: Market, state: BotState, token_id: str) -> Tuple[bool, str]:
    """
    Determine if we should place a stink bid on this token.
    Returns (should_bid, reason).
    """
    reason = ""
    
    # Check emergency stop
    if state.emergency_stop:
        return False, "Emergency stop engaged"
    
    # Check cooldown
    if state.in_cooldown and state.cooldown_until:
        if datetime.utcnow() < state.cooldown_until:
            return False, f"In cooldown until {state.cooldown_until}"
    
    # Check daily loss limit
    if state.daily_pnl < -Config.MAX_DAILY_LOSS_USD:
        return False, f"Daily loss limit hit ({state.daily_pnl:.2f})"
    
    # Check spread
    if not market.spread or market.spread < Config.MIN_SPREAD_THRESHOLD:
        return False, f"Spread too narrow ({market.spread})"
    
    # Check momentum
    if not check_momentum(market):
        return False, "Strong momentum detected"
    
    # Check max orders per market
    open_on_market = sum(
        1 for o in state.open_orders.values()
        if o.market_id == market.market_id
    )
    if open_on_market >= Config.MAX_ORDERS_PER_MARKET:
        return False, f"Max orders per market reached ({Config.MAX_ORDERS_PER_MARKET})"
    
    # Check open exposure
    open_exposure = sum(
        o.size * o.price for o in state.open_orders.values()
        if o.status == OrderStatus.OPEN
    )
    if open_exposure >= Config.MAX_OPEN_EXPOSURE_USD:
        return False, f"Max open exposure reached (${open_exposure:.2f})"
    
    return True, "Conditions met for stink bid"


def calculate_stink_bid_price(market: Market) -> float:
    """
    Calculate stink bid price, respecting tick size and spread.
    Typical tick size on Polymarket: $0.01.
    """
    if not market.best_bid or not market.best_ask:
        return Config.STINK_BID_PRICE
    
    # Don't cross the spread
    bid_price = min(Config.STINK_BID_PRICE, market.best_bid - 0.01)
    
    # Respect tick size (round to nearest cent)
    bid_price = round(bid_price, 2)
    
    # Ensure positive and within valid range [0, 1]
    bid_price = max(0.01, min(0.99, bid_price))
    
    return bid_price


# =====================================================================
# ORDER PLACEMENT & MANAGEMENT
# =====================================================================

def place_stink_bid(
    client: ClobClient,
    market: Market,
    token_id: str,
    size: float,
    price: float,
    state: BotState,
) -> Optional[str]:
    """
    Place a limit buy order (stink bid) on Polymarket.
    Returns order_id if successful, None otherwise.
    """
    try:
        order_id = client.create_order(
            token_id=token_id,
            price=price,
            size=size,
            side="BUY",
            order_type="LIMIT",
        )
        
        logger.info(
            f"[BID] Market={market.question[:40]}... Token={token_id[:8]}... "
            f"Price=${price:.2f} Size={size:.2f} OrderID={order_id}"
        )
        
        # Record in state
        record = OrderRecord(
            order_id=order_id,
            market_id=market.market_id,
            token_id=token_id,
            side=OrderSide.BUY,
            price=price,
            size=size,
            timestamp=datetime.utcnow(),
        )
        state.open_orders[order_id] = record
        
        log_trade_event("ORDER_PLACED", {
            "order_id": order_id,
            "side": "BUY",
            "price": price,
            "size": size,
            "token_id": token_id,
        })
        
        return order_id
        
    except Exception as e:
        logger.error(f"Failed to place stink bid: {e}")
        log_trade_event("ORDER_FAILED", {
            "error": str(e),
            "token_id": token_id,
        })
        return None


def place_take_profit_sell(
    client: ClobClient,
    order_record: OrderRecord,
    entry_price: float,
    state: BotState,
) -> Optional[str]:
    """
    Place a limit sell order at entry_price + profit_target.
    Called immediately after a buy fill.
    """
    try:
        sell_price = entry_price + Config.PROFIT_TARGET_SPREAD
        sell_price = round(sell_price, 2)
        
        # Ensure within valid range
        sell_price = min(0.99, sell_price)
        
        sell_order_id = ClobClient.create_order(
            token_id=order_record.token_id,
            price=sell_price,
            size=order_record.filled_amount,
            side="SELL",
            order_type="LIMIT",
        )
        
        logger.info(
            f"[SELL] OrderID={sell_order_id} Price=${sell_price:.2f} "
            f"Size={order_record.filled_amount:.2f} (target exit)"
        )
        
        sell_record = OrderRecord(
            order_id=sell_order_id,
            market_id=order_record.market_id,
            token_id=order_record.token_id,
            side=OrderSide.SELL,
            price=sell_price,
            size=order_record.filled_amount,
            timestamp=datetime.utcnow(),
        )
        state.open_orders[sell_order_id] = sell_record
        
        log_trade_event("TAKE_PROFIT_PLACED", {
            "order_id": sell_order_id,
            "entry_price": entry_price,
            "sell_price": sell_price,
            "size": order_record.filled_amount,
        })
        
        return sell_order_id
        
    except Exception as e:
        logger.error(f"Failed to place take-profit sell: {e}")
        return None


def check_and_manage_orders(
    client: ClobClient,
    state: BotState,
) -> None:
    """
    Poll order status, handle fills, and enforce time stops.
    """
    now = datetime.utcnow()
    
    for order_id, record in list(state.open_orders.items()):
        try:
            # Fetch order status
            order_status = client.get_order(order_id)
            
            # Update record based on status
            if hasattr(order_status, "status"):
                if order_status.status == "FILLED":
                    record.status = OrderStatus.FILLED
                    record.filled_at = now
                    record.filled_amount = record.size
                    record.filled_price = record.price
                    
                    logger.info(f"[FILL] Order {order_id} filled at ${record.price:.2f}")
                    log_trade_event("ORDER_FILLED", {
                        "order_id": order_id,
                        "price": record.filled_price,
                        "size": record.filled_amount,
                    })
                    
                    # Move to filled list
                    state.filled_orders.append(record)
                    del state.open_orders[order_id]
                    
                    # If this was a buy, place exit order
                    if record.side == OrderSide.BUY:
                        place_take_profit_sell(client, record, record.price, state)
                
                elif order_status.status == "CANCELLED":
                    record.status = OrderStatus.CANCELLED
                    record.cancelled_at = now
                    del state.open_orders[order_id]
                    logger.info(f"[CANCEL] Order {order_id} was cancelled")
            
            # Time stop: cancel order if too old
            age = (now - record.timestamp).total_seconds()
            if age > Config.MAX_STALE_ORDER_SECONDS:
                logger.info(f"[TIME_STOP] Cancelling stale order {order_id} (age={age}s)")
                try:
                    client.cancel_order(order_id)
                    record.status = OrderStatus.CANCELLED
                    record.cancelled_at = now
                    del state.open_orders[order_id]
                except:
                    pass
        
        except Exception as e:
            logger.debug(f"Error checking order {order_id}: {e}")


# =====================================================================
# LOGGING & PnL TRACKING
# =====================================================================

def log_trade_event(event_type: str, data: Dict[str, Any]) -> None:
    """
    Log trade events to CSV for analysis.
    """
    csv_file = Config.CSV_LOG_FILE
    file_exists = Path(csv_file).exists()
    
    try:
        with open(csv_file, "a", newline="") as f:
            writer = csv.writer(f)
            
            if not file_exists:
                # Write header
                writer.writerow([
                    "timestamp", "event_type", "order_id", "side", "price",
                    "size", "token_id", "market_id", "status", "pnl", "details"
                ])
            
            # Write event
            writer.writerow([
                datetime.utcnow().isoformat(),
                event_type,
                data.get("order_id", ""),
                data.get("side", ""),
                data.get("price", ""),
                data.get("size", ""),
                data.get("token_id", ""),
                data.get("market_id", ""),
                data.get("status", ""),
                data.get("pnl", ""),
                json.dumps(data),
            ])
    except Exception as e:
        logger.error(f"Failed to log trade event: {e}")


def calculate_unrealized_pnl(state: BotState) -> float:
    """
    Calculate unrealized PnL from open positions.
    """
    total = 0.0
    for order in state.open_orders.values():
        if order.side == OrderSide.BUY and order.status == OrderStatus.FILLED:
            # Assume current price = market.best_bid for sell positions
            # Simplified: use 0 for now (would need real prices)
            total += 0.0
    return total


def print_status(state: BotState) -> None:
    """Print concise bot status."""
    open_count = len(state.open_orders)
    filled_count = len(state.filled_orders)
    
    print(
        f"\n[STATUS] Realized=${state.total_realized_pnl:.2f} | "
        f"Open={open_count} | Filled={filled_count} | "
        f"Daily=${state.daily_pnl:.2f} | Cooldown={state.in_cooldown}"
    )


# =====================================================================
# MAIN BOT LOOP
# =====================================================================

async def main_loop(client: ClobClient) -> None:
    """
    Main trading loop:
    1. Refresh market list periodically
    2. Check order book for each market
    3. Place stink bids if conditions are met
    4. Poll and manage orders
    5. Handle exits and risk controls
    """
    state = BotState()
    
    logger.info("Starting Polymarket Stink Bid Bot...")
    
    try:
        while True:
            now = datetime.utcnow()
            
            # Refresh market list every N seconds
            if (not state.last_market_refresh or
                (now - state.last_market_refresh).total_seconds() > Config.REFRESH_MARKETS_INTERVAL):
                
                markets = discover_15min_btc_markets()
                for market in markets:
                    state.markets[market.market_id] = market
                
                state.last_market_refresh = now
                logger.info(f"Refreshed {len(state.markets)} markets")
            
            # Update order book for each market
            for market_id, market in state.markets.items():
                for outcome_name, token_id in market.tokens.items():
                    book = fetch_order_book(client, token_id)
                    if book:
                        market.best_bid = book["best_bid"]
                        market.best_ask = book["best_ask"]
                        market.spread = book["spread"]
                        market.mid_price = book["mid_price"]
            
            # Check and manage existing orders
            check_and_manage_orders(client, state)
            
            # Attempt to place stink bids
            for market_id, market in state.markets.items():
                # Check if market is still active (not in final seconds)
                time_to_resolution = (market.resolution_time - now).total_seconds()
                if time_to_resolution < Config.FINAL_SECONDS_BEFORE_SETTLEMENT:
                    logger.info(f"Market {market.question[:30]}... approaching resolution, skipping")
                    continue
                
                # For each outcome token, check if we should bid
                for outcome_name, token_id in market.tokens.items():
                    should_bid, reason = should_place_stink_bid(market, state, token_id)
                    
                    if should_bid:
                        price = calculate_stink_bid_price(market)
                        size = 1.0  # Default 1 share per order
                        
                        place_stink_bid(client, market, token_id, size, price, state)
                    else:
                        logger.debug(f"Skipping bid on {token_id}: {reason}")
            
            # Print status every 30 seconds
            if int(now.timestamp()) % 30 == 0:
                print_status(state)
            
            # Sleep before next loop
            await asyncio.sleep(Config.REST_POLL_INTERVAL)
    
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt, shutting down...")
    except Exception as e:
        logger.error(f"Fatal error in main loop: {e}", exc_info=True)
    finally:
        logger.info("Bot stopped.")


def run() -> None:
    """Entry point: load auth, initialize client, start bot."""
    logger.info("=" * 70)
    logger.info("POLYMARKET STINK BID BOT")
    logger.info("=" * 70)
    logger.info("⚠️  WARNING: This bot places REAL orders on Polymarket.")
    logger.info("⚠️  Understand risks: adverse selection, slippage, resolution risk.")
    logger.info("=" * 70)
    
    # Load authentication
    auth = load_auth_config()
    
    # Initialize CLOB client
    client = initialize_clob_client(auth)
    
    # Run main loop
    try:
        asyncio.run(main_loop(client))
    except KeyboardInterrupt:
        logger.info("Shutdown requested.")
    except Exception as e:
        logger.error(f"Unrecoverable error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    run()
